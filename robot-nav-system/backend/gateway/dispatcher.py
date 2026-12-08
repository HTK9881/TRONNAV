from typing import Any, Dict, Optional

from .sdk_registry import SDK_TEMPLATES
from .ssh_client import RobotSSHClient, SSHTarget
from .ws_client import EventHandler, RobotWSClient

_OMIT = object()


def render_template(node: Any, context: Dict[str, Any]) -> Any:
    """递归替换占位符，严格保留原类型：
    - '${key}'  : 必填参数，缺失抛 ValueError
    - '${key?}' : 可选参数，缺失或值为 None 时自动省略该字段
    """
    if isinstance(node, dict):
        result = {}
        for k, v in node.items():
            rendered = render_template(v, context)
            if rendered is not _OMIT:
                result[k] = rendered
        return result
    if isinstance(node, list):
        return [
            rendered
            for item in node
            if (rendered := render_template(item, context)) is not _OMIT
        ]
    if isinstance(node, str) and node.startswith("${") and node.endswith("}"):
        raw_key = node[2:-1]
        if raw_key.endswith("?"):
            key = raw_key[:-1]
            val = context.get(key)
            return _OMIT if val is None else val
        if raw_key not in context:
            raise ValueError(f"缺少必填参数: {raw_key}")
        return context[raw_key]
    return node


class RobotGateway:
    """网关层统一调度入口：业务层只传 Action 和业务参数，不感知底层是 WS 还是 SSH"""

    def __init__(
        self,
        url: str = "ws://10.192.1.2:5000",
        accid: Optional[str] = None,
        ssh_targets: Optional[Dict[str, SSHTarget]] = None,
    ):
        # accid 默认不传，start() 连上机器人后自动从推送中捕获；也可手动传参指定
        self.client = RobotWSClient(url=url, accid=accid)
        # 默认内置 main(limx@10.192.1.2 双密码自动校验) 与 orin(guest@10.192.1.3)
        self.ssh_client = RobotSSHClient(targets=ssh_targets)

    @property
    def accid(self) -> Optional[str]:
        return self.client.accid

    @property
    def robot_info(self) -> Dict[str, Any]:
        """最新机器人信息（含 status: STAND/WALK/SIT 等、battery、诊断状态）"""
        return self.client.robot_info

    async def start(self, wait_accid_timeout: float = 5.0) -> str:
        return await self.client.connect(wait_accid_timeout=wait_accid_timeout)

    async def stop(self) -> None:
        await self.client.close()

    async def verify_ssh(self, target: str = "main", timeout: float = 5.0) -> Dict[str, Any]:
        """校验机载电脑 SSH 连通性（target: 'main' -> 10.192.1.2, 'orin' -> 10.192.1.3）"""
        return await self.ssh_client.verify(target_name=target, timeout=timeout)

    def on_event(self, event_name: str, handler: EventHandler) -> None:
        self.client.on_event(event_name, handler)

    async def call(
        self,
        action: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        """通过统一 Action 下发指令（自动按 channel 路由到 WS 或 SSH）"""
        spec = SDK_TEMPLATES.get(action)
        if not spec:
            raise ValueError(f"未注册的 Action: {action}")

        channel = spec.get("channel", "ws")

        # SSH 通道：直接进机载电脑执行白名单命令模板（自动按 target 路由到 1.2 或 1.3）
        if channel == "ssh":
            return await self.ssh_client.run(
                command_tpl=spec["command"],
                params=params,
                target=spec.get("target", "main"),
                timeout=spec.get("timeout", 15.0),
            )

        # WS 通道：默认走厂家 WebSocket SDK
        if channel == "ws":
            if not self.client.accid:
                raise RuntimeError("尚未获取到机器人 accid，请先调用 start()")

            # 1. 渲染业务参数，原样保留模板里的 timestamp 和 guid
            payload = render_template(spec["payload"], params or {})
            # 2. 自动替换成当前连接机器人的真实 accid
            payload["accid"] = self.client.accid

            # 3. 通过 WebSocket 下发并等待对应回包
            return await self.client.send_raw(
                payload=payload,
                response_title=spec.get("response_title"),
                timeout=spec.get("timeout", 5.0),
            )

        raise ValueError(f"不支持的通道类型: {channel}")
