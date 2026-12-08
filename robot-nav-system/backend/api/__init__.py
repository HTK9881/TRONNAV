"""接口层（薄层）：FastAPI REST 路由与 WebSocket 实时推送。

原则：
- 只做参数校验、调用业务域方法、返回 core.protocol 的统一格式 {ok, code, message, data}
- 禁止在路由层直接拼厂商 SDK 字段或绕过 SafetyGuard / TaskEngine
"""
