"""离线开发与单元测试用的 MockGateway。

不连真机（10.192.1.2 / 10.192.1.3）时，业务模块与测试可直接注入 MockGateway，
验证业务流程、状态机流转和安全规则拦截。
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any, Callable, Coroutine


EventHandler = Callable[[str, dict[str, Any]], Any]


class MockGateway:
    """与 RobotGateway 接口兼容的轻量级内存替身。"""

    def __init__(self, accid: str = "MOCK_TRON2_001") -> None:
        self.accid = accid
        self.robot_info: dict[str, Any] = {
            "accid": accid,
            "battery": 85,
            "status": "STAND",
        }
        self.call_history: list[tuple[str, dict[str, Any]]] = []
        self._responses: dict[str, dict[str, Any]] = {}
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)
        self.started = False

    def set_response(self, action: str, response: dict[str, Any]) -> None:
        """为指定 Action 预设返回值。"""
        self._responses[action] = response

    async def start(self) -> None:
        self.started = True

    async def stop(self) -> None:
        self.started = False

    async def call(self, action: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = dict(params or {})
        self.call_history.append((action, payload))
        if action in self._responses:
            return self._responses[action]
        return {"result": "success", "action": action, "params": payload}

    def on_event(self, event: str, handler: EventHandler) -> None:
        self._handlers[event].append(handler)

    async def emit_event(self, event: str, data: dict[str, Any]) -> None:
        """测试时主动模拟机器人上报事件（如心跳、位姿、导航结果）。"""
        for handler in self._handlers.get(event, []):
            res = handler(event, data)
            if asyncio.iscoroutine(res):
                await res

    def verify_ssh(self, target: str = "main") -> dict[str, Any]:
        return {"ok": True, "target": target, "mock": True}
