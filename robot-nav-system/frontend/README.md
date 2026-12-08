# Frontend（桌面控制端 / 移动端监控端）

此目录由前端负责同学初始化（如 Vite + React / Vue / Electron）。

对接后端前请先阅读根目录的 [README.md](../README.md) 与 [AI_RULES.md](../AI_RULES.md)：
- 所有 HTTP 接口统一返回 `{ "ok": bool, "code": str, "message": str, "data": any }`
- 控制端操作前需先申请控制权租约（`ControlLease`），未获控制权的终端仅可只读查看
- **急停按钮**不受控制权与任务状态限制，任何时候点击必须立即下发
- 任何运动任务请求必须携带唯一 `request_id`（防连点/重试重复下发）
