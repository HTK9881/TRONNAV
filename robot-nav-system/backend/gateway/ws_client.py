import asyncio
import json
from collections import deque
from typing import Any, Awaitable, Callable, Dict, List, Optional, Union
import websockets

from .sdk_registry import NOTIFY_EVENT_MAP

EventHandler = Callable[[str, Dict[str, Any]], Union[Awaitable[None], None]]


class RobotWSClient:
    """机器人 WebSocket 通信客户端（自动捕获 accid、匹配回包、分发推送事件）"""

    def __init__(self, url: str = "ws://10.192.1.2:5000", accid: Optional[str] = None):
        self.url = url
        self.accid: Optional[str] = accid
        self.robot_info: Dict[str, Any] = {}
        self._accid_ready = asyncio.Event()
        if accid:
            self._accid_ready.set()

        self._ws = None
        self._recv_task: Optional[asyncio.Task] = None
        # 按 response_title 队列匹配回包（兼容固定 guid）
        self._pending: Dict[str, deque] = {}
        self._event_handlers: Dict[str, List[EventHandler]] = {}

    async def connect(self, wait_accid_timeout: float = 5.0) -> str:
        """连接机器人 WebSocket，并等待自动捕获真实 accid"""
        self._ws = await websockets.connect(self.url, ping_interval=20, ping_timeout=20)
        self._recv_task = asyncio.create_task(self._recv_loop())

        if not self.accid:
            try:
                await asyncio.wait_for(self._accid_ready.wait(), timeout=wait_accid_timeout)
            except asyncio.TimeoutError:
                await self.close()
                raise TimeoutError("已连上 WebSocket，但超时未收到机器人推送的 accid")
        return self.accid

    async def close(self) -> None:
        if self._recv_task:
            self._recv_task.cancel()
            try:
                await self._recv_task
            except asyncio.CancelledError:
                pass
            self._recv_task = None
        if self._ws:
            await self._ws.close()
            self._ws = None

    def on_event(self, event_name: str, handler: EventHandler) -> None:
        """订阅内部统一事件（Event.*）"""
        self._event_handlers.setdefault(event_name, []).append(handler)

    async def send_raw(
        self,
        payload: Dict[str, Any],
        response_title: Optional[str] = None,
        timeout: float = 5.0,
    ) -> Optional[Dict[str, Any]]:
        if not self._ws:
            raise RuntimeError("WebSocket 未连接，请先调用 start() / connect()")

        if not response_title:
            await self._ws.send(json.dumps(payload))
            return None

        loop = asyncio.get_running_loop()
        fut = loop.create_future()
        queue = self._pending.setdefault(response_title, deque())
        queue.append(fut)
        try:
            await self._ws.send(json.dumps(payload))
            return await asyncio.wait_for(fut, timeout=timeout)
        finally:
            if fut in queue:
                queue.remove(fut)

    async def _recv_loop(self) -> None:
        async for raw in self._ws:
            msg = json.loads(raw)
            title = msg.get("title", "")

            # 1. 自动捕获真实 accid
            msg_accid = msg.get("accid")
            if msg_accid and not self.accid:
                self.accid = msg_accid
                self._accid_ready.set()

            # 2. 缓存每秒上报的机器人基础信息（status / battery / 诊断状态）
            if title == "notify_robot_info":
                self.robot_info = msg.get("data", {})

            # 3. 匹配等待中的响应包
            queue = self._pending.get(title)
            if queue:
                fut = queue.popleft()
                if not fut.done():
                    fut.set_result(msg)
                continue

            # 4. 机器人主动推送 notify_* -> 统一 Event
            event_name = NOTIFY_EVENT_MAP.get(title)
            if event_name:
                for handler in self._event_handlers.get(event_name, []):
                    res = handler(event_name, msg.get("data", {}))
                    if asyncio.iscoroutine(res):
                        asyncio.create_task(res)
