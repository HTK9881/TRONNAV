import re
import time
from typing import Any, Dict, Optional

from .control_lease import ControlLease
from .protocol import ErrorCode, fail, ok
from .task_engine import TaskEngine

# 非法地图名字符：路径分隔符、..、控制字符
_INVALID_MAP_NAME_RE = re.compile(r"[/\\]|\.\.|[\x00-\x1f\x7f]")


class SafetyGuard:
    """全系统共用安全校验（急停永远放行、3秒位姿过期禁发、任务中禁改图、地图名合法性）"""

    def __init__(
        self,
        lease: ControlLease,
        tasks: TaskEngine,
        pose_max_age_sec: float = 3.0,
        heartbeat_max_age_sec: float = 3.0,
    ):
        self.lease = lease
        self.tasks = tasks
        self.pose_max_age_sec = pose_max_age_sec
        self.heartbeat_max_age_sec = heartbeat_max_age_sec

        self._last_heartbeat_at: Optional[float] = None
        self._last_pose_at: Optional[float] = None
        self._last_pose: Optional[Dict[str, Any]] = None
        self._localization_valid: bool = False

    def bind_gateway(self, gw: Any) -> None:
        """可选：绑定 RobotGateway，自动追踪心跳与位姿更新时间"""
        gw.on_event("event.robot.info", lambda _ev, data: self.update_heartbeat(data))
        gw.on_event("event.navigation.pose", lambda _ev, data: self.update_pose(data))

    def update_heartbeat(self, _info: Optional[Dict[str, Any]] = None) -> None:
        self._last_heartbeat_at = time.monotonic()

    def update_pose(self, pose: Dict[str, Any]) -> None:
        self._last_pose_at = time.monotonic()
        self._last_pose = dict(pose)

    def set_localization_valid(self, valid: bool) -> None:
        """由定位模块在确认重定位成功/失效时更新"""
        self._localization_valid = valid

    def is_robot_online(self) -> bool:
        if self._last_heartbeat_at is None:
            return False
        return (time.monotonic() - self._last_heartbeat_at) <= self.heartbeat_max_age_sec

    def get_pose_age(self) -> Optional[float]:
        if self._last_pose_at is None:
            return None
        return round(time.monotonic() - self._last_pose_at, 3)

    def check_emergency_stop(self) -> Dict[str, Any]:
        """急停永远放行，不受控制权、任务锁和任何校验限制"""
        return ok({"bypass": True}, message="急停放行")

    def check_map_name(self, map_name: str) -> Dict[str, Any]:
        """校验地图名称合法性"""
        if not map_name or not map_name.strip():
            return fail(ErrorCode.INVALID_PARAMS, "地图名称不能为空")
        if map_name.strip() == "." or _INVALID_MAP_NAME_RE.search(map_name):
            return fail(
                ErrorCode.INVALID_PARAMS,
                "地图名称包含非法字符（禁止 /、\\、..、单独的 . 或控制字符）",
                data={"map_name": map_name},
            )
        return ok({"map_name": map_name})

    def _check_online_and_control(self, client_id: str) -> Dict[str, Any]:
        if not self.is_robot_online():
            return fail(
                ErrorCode.ROBOT_OFFLINE,
                f"机器人离线或超过 {self.heartbeat_max_age_sec} 秒未上报状态",
            )
        return self.lease.require_control(client_id)

    def check_can_mapping(self, client_id: str) -> Dict[str, Any]:
        """建图前共用安全校验：在线 + 控制权 + 当前无运行中任务"""
        res = self._check_online_and_control(client_id)
        if not res["ok"]:
            return res

        active = self.tasks.get_active_task()
        if active is not None:
            return fail(
                ErrorCode.TASK_BUSY,
                f"当前有任务 ({active['task_type']}) 执行中，禁止开始建图",
                data={"active_task": active},
            )
        return ok()

    def check_can_navigate(self, client_id: str) -> Dict[str, Any]:
        """导航前共用安全校验：在线 + 控制权 + 定位有效 + 位姿<=3秒 + 当前无运行中任务"""
        res = self._check_online_and_control(client_id)
        if not res["ok"]:
            return res

        if not self._localization_valid:
            return fail(
                ErrorCode.LOCALIZATION_INVALID,
                "当前定位无效，禁止下发新导航",
            )

        pose_age = self.get_pose_age()
        if pose_age is None or pose_age > self.pose_max_age_sec:
            return fail(
                ErrorCode.POSE_EXPIRED,
                f"位姿数据缺失或超过 {self.pose_max_age_sec} 秒未更新，禁止下发新导航",
                data={"pose_age_sec": pose_age},
            )

        active = self.tasks.get_active_task()
        if active is not None:
            return fail(
                ErrorCode.TASK_BUSY,
                f"当前有任务 ({active['task_type']}) 执行中，旧任务结束前禁止开启新导航",
                data={"active_task": active},
            )
        return ok({"pose_age_sec": pose_age, "pose": self._last_pose})

    def check_can_edit_map(self, map_name: Optional[str] = None) -> Dict[str, Any]:
        """换图 / 修图 / 改点位或路线前校验：任务中禁止修改 + 地图名合法性"""
        active = self.tasks.get_active_task()
        if active is not None:
            return fail(
                ErrorCode.MAP_LOCKED,
                f"任务 ({active['task_type']}) 执行中，禁止换图、修图或修改点位/路线",
                data={"active_task": active},
            )
        if map_name is not None:
            return self.check_map_name(map_name)
        return ok()
