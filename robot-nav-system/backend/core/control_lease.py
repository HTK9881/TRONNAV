import time
from typing import Any, Dict, Optional

from .protocol import ErrorCode, fail, ok


class ControlLease:
    """单控制端租约管理（查看/控制分离、人工接管不抢权、切换控制端前核对任务）"""

    def __init__(self):
        self._owner: Optional[str] = None
        self._acquired_at: Optional[float] = None
        self._manual_takeover: bool = False

    @property
    def manual_takeover(self) -> bool:
        return self._manual_takeover

    def get_owner(self) -> Optional[str]:
        """查询当前持有控制权的 client_id（无人持有返回 None）"""
        return self._owner

    def get_status(self) -> Dict[str, Any]:
        return {
            "owner": self._owner,
            "acquired_at": self._acquired_at,
            "manual_takeover": self._manual_takeover,
        }

    def set_manual_takeover(self, active: bool) -> Dict[str, Any]:
        """设置人工接管状态：进入人工接管时立即清空软件控制权，且禁止自动抢权"""
        self._manual_takeover = active
        if active:
            self._owner = None
            self._acquired_at = None
        return ok(self.get_status())

    def acquire(
        self,
        client_id: str,
        force: bool = False,
        has_active_task: bool = False,
    ) -> Dict[str, Any]:
        """申请控制权：
        - 人工接管期间禁止任何软件端获取控制权；
        - 已有其他控制端时，默认拒绝（force=True 且确认任务状态后才可交接）。
        """
        if not client_id:
            return fail(ErrorCode.INVALID_PARAMS, "client_id 不能为空")

        if self._manual_takeover:
            return fail(
                ErrorCode.MANUAL_TAKEOVER,
                "当前处于人工接管状态，禁止软件端获取控制权",
                data=self.get_status(),
            )

        if self._owner is None or self._owner == client_id:
            self._owner = client_id
            self._acquired_at = time.time()
            return ok(self.get_status(), message="已获取控制权")

        if not force:
            return fail(
                ErrorCode.NO_CONTROL_LEASE,
                f"当前控制权归属 {self._owner}，本端仅可查看；切换前请先核对真实任务",
                data={**self.get_status(), "has_active_task": has_active_task},
            )

        if has_active_task:
            return fail(
                ErrorCode.TASK_BUSY,
                f"当前有运动任务执行中，请先核对或结束任务再从 {self._owner} 切换控制权",
                data=self.get_status(),
            )

        self._owner = client_id
        self._acquired_at = time.time()
        return ok(self.get_status(), message="已切换控制权")

    def release(self, client_id: str) -> Dict[str, Any]:
        """释放控制权（仅当前持有者可释放）"""
        if self._owner and self._owner != client_id:
            return fail(
                ErrorCode.NO_CONTROL_LEASE,
                f"当前控制权归属 {self._owner}，无权释放",
                data=self.get_status(),
            )
        self._owner = None
        self._acquired_at = None
        return ok(self.get_status(), message="已释放控制权")

    def require_control(self, client_id: str) -> Dict[str, Any]:
        """校验 client_id 是否有权下发运动指令"""
        if not client_id:
            return fail(ErrorCode.INVALID_PARAMS, "client_id 不能为空")

        if self._manual_takeover:
            return fail(
                ErrorCode.MANUAL_TAKEOVER,
                "当前处于人工接管状态，禁止下发运动指令",
                data=self.get_status(),
            )

        if self._owner != client_id:
            return fail(
                ErrorCode.NO_CONTROL_LEASE,
                f"当前控制权归属 {self._owner or '无人'}，请先获取控制权",
                data=self.get_status(),
            )

        return ok(self.get_status())
