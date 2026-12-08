# AI & 团队开发铁律（AI_RULES.md）

本文件用于约束 **所有开发者及 AI 编程助手（Copilot / Cursor / Claude 等）**。
在编写或修改任何代码前，必须完整遵守以下规则。

---

## 1. 禁区：不要随意改动已锁定的底层目录

以下两个目录为全组共用底座，**业务开发期间禁止修改**：

1. `backend/gateway/` — 底层通讯与 LimX SDK 映射层
2. `backend/core/` — 系统级安全校验、任务状态机、控制权租约、统一协议

如果发现厂商 SDK 字段变更或需要新增指令，**只由负责人统一修改** `backend/gateway/actions.py` 与 `backend/gateway/sdk_registry.py`，不要在业务代码里绕过网关。

---

## 2. 通讯铁律（必须走 Gateway）

- **禁止**在业务代码（`navigation/`、`device/`、`perception/`、`api/`）中直接引入 `websockets`、`paramiko` 或 `subprocess` 连接机器人。
- **禁止**在业务代码中硬编码厂商协议字段（如 `request_navi_start`、`accid`、`guid`、`10.192.1.2`、`10.192.1.3`）。
- **必须**先查阅 `backend/gateway/actions.py`，统一通过：
  - `await gw.call(Action.XXX, params)` 下发指令
  - `gw.on_event(Event.XXX, handler)` 订阅机器人推送事件

---

## 3. 安全与状态铁律（必须走 Core）

每个业务动作必须经过 `backend/core/` 的对应门禁，不允许绕过：

1. **统一返回格式**：所有对外服务方法与 API 必须返回 `core.ok(data, message)` 或 `core.fail(ErrorCode.XXX, message, data)`，格式固定为：
   ```json
   { "ok": true, "code": "OK", "message": "ok", "data": {} }
   ```
2. **急停最高优先级**：急停接口只调用 `guard.check_emergency_stop()`，**禁止**检查控制权、在线状态或当前任务，任何情况下必须立即下发。
3. **控制权隔离**：
   - 仅持有 `ControlLease` 的唯一客户端允许发控制/运动指令；未持权客户端只读。
   - 当人工接管（手柄/物理遥控）生效时，`ControlLease.set_manual_takeover(True)` 会锁死软件抢权，禁止代码强行覆写。
4. **运动任务必须走 8 态状态机**：
   - 状态集合：`validating` → `accepted` → `executing` → `canceling` → `succeeded` / `canceled` / `failed` / `needs_check`。
   - 同一时间只能有 1 个活跃运动任务（由 `TaskEngine` 强制互斥）。
   - 所有任务创建请求必须带 `request_id`，自动防连点/重试重复执行。
   - 断线时不可直接判成功/失败，必须调用 `tasks.mark_active_needs_check(reason)`。
5. **导航/建图/改图前必检**：
   - 导航前必调 `guard.check_can_navigate(client_id)`（校验在线、控制权、定位有效、位姿 3 秒内有效、无活跃任务）。
   - 建图前必调 `guard.check_can_mapping(client_id)`。
   - 删除/重命名/编辑地图前必调 `guard.check_can_edit_map(map_name)`（任务执行中锁死改图，且拦截非法路径字符）。

---

## 4. 依赖注入与目录边界

- **禁止**在业务模块内部 `RobotGateway()`、`TaskEngine()`、`ControlLease()`、`SafetyGuard()` 各自实例化。
- **必须**在业务类的 `__init__(self, gw, tasks, guard, ...)` 中接收由 `backend/main.py` 注入的共享实例。
- **只改自己负责的目录**：
  - 成员 A：`backend/navigation/` + `backend/api/routes_nav.py`
  - 成员 B：`backend/device/` + `backend/perception/` + `backend/api/routes_device.py`
  - 成员 C：`frontend/` + 对齐本文件第 5 节接口契约

---

## 5. 前后端接口契约（REST + WebSocket）

前后端联调统一按以下约定开发，**禁止私自修改外层响应结构或错误码**。

### 5.1 通用约定
- **REST 前缀**：`/api/v1`（默认后端地址 `http://127.0.0.1:8000`）
- **统一响应体**：无论成功还是业务拒绝，HTTP 返回 `200` + 统一 JSON（来自 `core.ok` / `core.fail`）：
  ```json
  { "ok": true, "code": "OK", "message": "ok", "data": {} }
  ```
- **通用字段**：
  - 控制/写操作请求必须在 Header `X-Client-Id` 或 Body `client_id` 中携带终端标识（如 `"pc-main"`、`"mobile-01"`）。
  - 创建运动任务（建图 / 导航 / 回充等）必须在 Body 中携带唯一 `request_id`（UUID），用于防连点与重试去重。
  - 急停接口**无需**控制权校验，任何终端随时可调。

### 5.2 核心 REST 接口清单

| 模块 | 方法与路径 | 说明 | 核心入参（Body / Path） |
| --- | --- | --- | --- |
| **系统与租约** | `GET /api/v1/system/status` | 获取在线状态、电量、当前控制端、活跃任务 | 无 |
| | `POST /api/v1/lease/acquire` | 申请控制权 | `{"client_id": str, "force": bool}` |
| | `POST /api/v1/lease/release` | 释放控制权 | `{"client_id": str}` |
| **急停与底盘** | `POST /api/v1/device/emergency-stop` | **最高优先级急停**（直通） | 无 |
| | `POST /api/v1/device/base/stand` | 起立 | `{"client_id": str}` |
| | `POST /api/v1/device/base/walk` | 切换行走模式 | `{"client_id": str}` |
| | `POST /api/v1/device/base/sitdown` | 蹲下 | `{"client_id": str}` |
| | `POST /api/v1/device/base/twist` | 速度遥控（高频建议走 WS） | `{"client_id": str, "x": float, "y": float, "z": float}` |
| | `POST /api/v1/device/base/recover` | 摔倒恢复 | `{"client_id": str}` |
| **机械臂/夹爪** | `POST /api/v1/device/arm/move-joint` | 关节运动 MoveJ | `{"client_id": str, "q": list[float], "time": float}` |
| | `POST /api/v1/device/arm/move-pose` | 末端位姿运动 MoveP | `{"client_id": str, "pos": list[float], "speed": float}` |
| | `POST /api/v1/device/gripper/command` | 夹爪控制 | `{"client_id": str, "position": float, "max_effort": float}` |
| **建图** | `POST /api/v1/mapping/start` | 开始建图（走 `TaskEngine`） | `{"client_id": str, "request_id": str}` |
| | `POST /api/v1/mapping/stop` | 停止建图 | `{"client_id": str}` |
| | `POST /api/v1/mapping/save` | 保存地图（校验非法字符） | `{"client_id": str, "map_name": str}` |
| | `GET /api/v1/mapping/preview-url` | 获取建图预览图 URL（<=1Hz） | 无 |
| **地图管理** | `GET /api/v1/maps` | 获取地图列表 | 无 |
| | `POST /api/v1/maps/activate` | 切换/激活地图 | `{"client_id": str, "map_name": str}` |
| | `POST /api/v1/maps/rename` | 重命名地图（任务中锁定） | `{"client_id": str, "old_map_name": str, "new_map_name": str}` |
| | `DELETE /api/v1/maps/{map_name}` | 删除地图（任务中锁定） | Header `X-Client-Id` |
| **定位与导航** | `POST /api/v1/localization/start` | 自动重定位 | `{"client_id": str}` |
| | `POST /api/v1/localization/stop` | 停止定位 | `{"client_id": str}` |
| | `POST /api/v1/nav/goal` | 下发导航目标点（走 `TaskEngine`） | `{"client_id": str, "request_id": str, "x": float, "y": float, "yaw": float}` |
| | `POST /api/v1/nav/cancel` | 取消当前导航 | `{"client_id": str}` |
| | `POST /api/v1/nav/speed-gear` | 设置速度档位 | `{"client_id": str, "gear": "low" \| "medium" \| "high"}` |
| **回充** | `GET /api/v1/dock/status` | 查询回充状态 | 无 |
| | `POST /api/v1/dock/start` | 开始回充（走 `TaskEngine`） | `{"client_id": str, "request_id": str, "dock_id": int \| null}` |
| | `POST /api/v1/dock/cancel` | 取消回充/下桩 | `{"client_id": str}` |
| | `POST /api/v1/dock/undock` | 下桩 | `{"client_id": str, "request_id": str}` |
| **腰部相机** | `POST /api/v1/camera/waist/start` | 启动 Orin 腰部相机桥接 | `{"client_id": str, "mros_ip_list": "10.192.1.2"}` |
| | `POST /api/v1/camera/waist/stop` | 停止腰部相机桥接 | `{"client_id": str}` |
| | `GET /api/v1/camera/waist/status` | 查询相机桥接与话题状态 | 无 |
| **任务查询** | `GET /api/v1/tasks/active` | 查询当前活跃运动任务 | 无 |
| | `GET /api/v1/tasks/{task_id}` | 查询指定任务状态与历史 | 无 |

### 5.3 实时推送 WebSocket（`/ws/events`）

前端连接 `ws://<backend_host>:8000/ws/events?client_id=<id>`，服务端统一推送如下信封格式：

```json
{
  "event": "event.navigation.pose",
  "ts": 1733700000.123,
  "data": { "x": 1.2, "y": 0.5, "yaw": 0.0 }
}
```

前端需要处理的核心 `event` 类型：
- `event.robot.info`：每秒心跳（电量 `battery`、底盘状态 `status`、在线状态）
- `event.navigation.pose`：实时位姿（`x`, `y`, `yaw`；超过 3 秒未更新前端应置灰“导航”按钮）
- `event.task.state`：`TaskEngine` 状态变更（含 `task_id`、`state`、8 态之一，若为 `needs_check` 需弹窗提示人工核对）
- `event.lease.changed`：控制权持有人变更 / 人工接管状态变更
- `event.base.*`：起立、行走、蹲下、摔倒恢复结果及异常告警

---

## 6. 代码交付自检清单（AI 写完代码后必须核对）

- [ ] 没有修改 `backend/gateway/` 和 `backend/core/`
- [ ] 没有在业务文件里出现厂商原始字段名或 IP 地址
- [ ] 所有运动/改图入口都先调用了 `SafetyGuard` 对应检查
- [ ] 所有返回值符合 `ok()` / `fail()` 统一结构，接口路径与入参符合第 5 节契约
- [ ] 附带了基于 `backend/tests/mock_gateway.py` 的可运行单元测试（无需连真机即可通过）
