# LimX TRON2 机器人导航与控制系统

面向 **3 人并行协作 + AI 辅助开发** 设计的模块化机器人控制与导航系统。

> **给同事和 AI 的第一条说明**：
> 开始写任何业务代码前，请先阅读 [AI_RULES.md](AI_RULES.md)。如果你使用 Copilot / Cursor / Claude 等 AI 编程工具，**请把 `AI_RULES.md` 一起附给 AI**，可避免破坏底层通讯与安全红线。

---

## 1. 整体架构

系统严格分为四层，下层对上层稳定，避免 3 人并行开发互相改崩：

```text
前端交互层 (frontend/)        ── 桌面控制端 / 移动端监控端
        │ HTTP + WebSocket
接口层 (backend/api/)         ── FastAPI 路由与事件推送（薄层，不写业务逻辑）
        │
业务域层 (3人并行开发)         ── navigation/ | device/ | perception/
        │ 依赖注入 (gw, lease, tasks, guard)
共用规则层 (backend/core/)    ── 【已锁定】8态状态机 / 控制权租约 / 5条安全校验 / 统一响应
协议适配层 (backend/gateway/) ── 【已锁定】WebSocket + SSH + 50 Action / 8 Event 映射
        │
LimX TRON2 机器人             ── 主控 10.192.1.2 (WS:5000 + SSH) | Orin 10.192.1.3 (SSH)
```

---

## 2. 目录结构与分工

```text
robot-nav-system/
├── README.md                   # 本文档（项目总览与快速上手）
├── AI_RULES.md                 # 给团队成员和 AI 编程助手的强制开发规范
├── backend/
│   ├── main.py                 # 唯一组装入口（创建 AppContext 并注入各业务模块）
│   ├── requirements.txt        # Python 依赖
│   ├── gateway/                # 【已写好，业务开发勿改】底层通讯与厂商 SDK 映射
│   │   ├── actions.py          # 全部 50 个 Action 与 8 个 Event 常量（查表入口）
│   │   ├── sdk_registry.py     # 厂商协议模板（SDK 升级时唯一需要改的文件）
│   │   ├── ws_client.py        # ws://10.192.1.2:5000 客户端（自动捕获 accid）
│   │   ├── ssh_client.py       # 主控(10.192.1.2双密码自动探测) & Orin(10.192.1.3) SSH
│   │   └── dispatcher.py       # RobotGateway.call() / on_event()
│   ├── core/                   # 【已写好，业务开发勿改】系统级安全与状态机规则
│   │   ├── protocol.py         # 统一返回格式 ok() / fail() 与 ErrorCode
│   │   ├── task_engine.py      # 8态任务状态机 + 单运动任务互斥 + request_id 防重
│   │   ├── control_lease.py    # 单控制端租约 + 人工接管锁
│   │   └── safety_guard.py     # 急停放行 / 在线 / 定位 / 3秒位姿超时 / 禁改图
│   ├── navigation/             # 【成员 A】建图、地图管理、定位、导航、自动回充
│   ├── device/                 # 【成员 B】底盘运动、机械臂/夹爪、急停、设备自检
│   ├── perception/             # 【成员 B/C】Orin 腰部相机 D435i 启停与视频流
│   ├── api/                    # FastAPI 路由与 WebSocket 推送
│   └── tests/
│       └── mock_gateway.py     # 无真机时的离线开发/单测替身
└── frontend/                   # 【成员 C】前端界面
```

---

## 3. 快速开始

### 3.1 安装后端依赖（Python 3.10+）

```bash
cd backend
pip install -r requirements.txt
```

### 3.2 环境变量（可选）

默认已内置机器人地址与登录配置，如需覆盖可通过环境变量设置：

| 变量名 | 默认值 | 说明 |
| --- | --- | --- |
| `ROBOT_WS_URL` | `ws://10.192.1.2:5000` | 主控 SDK WebSocket 地址 |
| `ROBOT_MAIN_SSH_PASSWORDS` | 内置双密码自动探测 | 主控 SSH 候选密码，多个用 `\|\|` 分隔 |
| `ROBOT_ORIN_SSH_PASSWORD` | `123456` | Orin (`guest@10.192.1.3`) SSH 密码 |

### 3.3 验证环境

```bash
cd backend
python3 main.py
```

---

## 4. 业务模块标准写法（示例）

所有业务类都通过构造函数接收 `gw`, `tasks`, `guard`（依赖注入），不自己创建连接：

```python
from gateway import Action
from core import TaskState, ok, fail, ErrorCode


class NavigatorService:
    def __init__(self, gw, tasks, guard):
        self.gw = gw
        self.tasks = tasks
        self.guard = guard

    async def start_navigation(self, client_id: str, request_id: str, x: float, y: float, yaw: float):
        # 1. 先过安全门禁（在线 + 控制权 + 定位有效 + 3秒位姿未过期 + 无活跃任务）
        check = self.guard.check_can_navigate(client_id)
        if not check["ok"]:
            return check

        # 2. 创建任务（自动处理单运动任务互斥 + request_id 防重）
        created = self.tasks.create_task("navigate", request_id, client_id, {"x": x, "y": y, "yaw": yaw})
        if not created["ok"]:
            return created
        task_id = created["data"]["task_id"]

        # 3. 通过 Action 常量调用网关（禁止出现厂商字段名）
        self.tasks.update_state(task_id, TaskState.ACCEPTED)
        resp = await self.gw.call(Action.NAVI_GOAL_SET, {"x": x, "y": y, "yaw": yaw})
        self.tasks.update_state(task_id, TaskState.EXECUTING)
        return ok({"task_id": task_id, "robot_resp": resp})
```

### 离线开发（没有真机时）

使用 `backend/tests/mock_gateway.py` 里的 `MockGateway` 替换 `RobotGateway`，配合 `guard.bind_gateway(mock_gw)` 和 `await mock_gw.emit_event(...)`，即可在自己电脑上完整跑通业务逻辑和单元测试。

---

## 5. 给同事使用 AI 开发的建议提示词

在让 AI 帮你写某个模块时，直接把下面这句话贴到对话开头：

> 请先阅读项目根目录的 `AI_RULES.md`、`backend/gateway/actions.py` 和 `backend/core/__init__.py`。
> 我现在要开发 `backend/navigation/navigator.py`（换成你的目标文件），请严格遵守 `AI_RULES.md` 中的边界和规范，不要修改 `backend/gateway/` 和 `backend/core/`，并顺手用 `MockGateway` 写一个单元测试。
