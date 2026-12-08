"""后端唯一组装入口（Composition Root）。

所有业务模块（navigation / device / perception / api）都从这里接收
共享的 gw、lease、tasks、guard 实例，禁止在业务模块里各自 new 连接或状态机。
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from core import ControlLease, SafetyGuard, TaskEngine
from gateway import RobotGateway


@dataclass
class AppContext:
    """全系统共享上下文，通过依赖注入传给各业务模块。"""

    gw: RobotGateway
    lease: ControlLease
    tasks: TaskEngine
    guard: SafetyGuard


def create_app_context(
    robot_ws_url: str | None = None,
    pose_max_age_sec: float = 3.0,
    heartbeat_max_age_sec: float = 3.0,
) -> AppContext:
    """组装网关与共用规则层。"""
    url = robot_ws_url or os.getenv("ROBOT_WS_URL", "ws://10.192.1.2:5000")
    gw = RobotGateway(url=url)
    lease = ControlLease()
    tasks = TaskEngine()
    guard = SafetyGuard(
        lease=lease,
        tasks=tasks,
        pose_max_age_sec=pose_max_age_sec,
        heartbeat_max_age_sec=heartbeat_max_age_sec,
    )
    # 自动监听 event.robot.info 与 event.navigation.pose，维护在线心跳和 3 秒位姿时效
    guard.bind_gateway(gw)
    return AppContext(gw=gw, lease=lease, tasks=tasks, guard=guard)


if __name__ == "__main__":
    ctx = create_app_context()
    print(f"AppContext 已就绪，目标机器人地址: {ctx.gw._ws_url}")
    print("提示：业务模块开发完成后，在此处注册 FastAPI 路由与生命周期（start/stop）。")
