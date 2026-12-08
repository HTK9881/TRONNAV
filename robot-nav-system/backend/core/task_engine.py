import time
import uuid
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from .protocol import ErrorCode, fail, ok


class TaskState(str, Enum):
    """全系统统一 8 态任务状态（固定 8 个，不得自造）"""

    VALIDATING = "validating"      # 校验中
    ACCEPTED = "accepted"          # 已接受
    EXECUTING = "executing"        # 执行中
    CANCELING = "canceling"        # 取消中
    SUCCEEDED = "succeeded"        # 成功
    CANCELED = "canceled"          # 已取消
    FAILED = "failed"              # 失败
    NEEDS_CHECK = "needs_check"    # 结果待核对（断线/超时/反馈不明）


# 视为“仍占用机器人”的活动状态
ACTIVE_STATES = {
    TaskState.VALIDATING,
    TaskState.ACCEPTED,
    TaskState.EXECUTING,
    TaskState.CANCELING,
}

# 终态（终态任务不可再流转）
TERMINAL_STATES = {
    TaskState.SUCCEEDED,
    TaskState.CANCELED,
    TaskState.FAILED,
    TaskState.NEEDS_CHECK,
}

# 合法状态流转表
_ALLOWED_TRANSITIONS = {
    TaskState.VALIDATING: {TaskState.ACCEPTED, TaskState.FAILED, TaskState.CANCELED, TaskState.NEEDS_CHECK},
    TaskState.ACCEPTED: {TaskState.EXECUTING, TaskState.CANCELING, TaskState.SUCCEEDED, TaskState.FAILED, TaskState.NEEDS_CHECK},
    TaskState.EXECUTING: {TaskState.CANCELING, TaskState.SUCCEEDED, TaskState.FAILED, TaskState.NEEDS_CHECK},
    TaskState.CANCELING: {TaskState.CANCELED, TaskState.FAILED, TaskState.NEEDS_CHECK},
    TaskState.SUCCEEDED: set(),
    TaskState.CANCELED: set(),
    TaskState.FAILED: set(),
    TaskState.NEEDS_CHECK: set(),
}

StateListener = Callable[[Dict[str, Any]], None]


class TaskEngine:
    """单运动任务互斥 + 8 态状态机 + request_id 幂等去重 + 断线核对"""

    def __init__(self):
        self._tasks: Dict[str, Dict[str, Any]] = {}
        self._request_index: Dict[str, str] = {}  # request_id -> task_id
        self._active_task_id: Optional[str] = None
        self._listeners: List[StateListener] = []

    def on_state_change(self, listener: StateListener) -> None:
        """订阅任务状态变化（可用于 WS 推送给前端）"""
        self._listeners.append(listener)

    def _emit(self, task: Dict[str, Any]) -> None:
        snapshot = dict(task)
        for listener in self._listeners:
            listener(snapshot)

    def get_active_task(self) -> Optional[Dict[str, Any]]:
        """获取当前正在占用机器人的任务，没有则返回 None"""
        if not self._active_task_id:
            return None
        task = self._tasks.get(self._active_task_id)
        if not task or TaskState(task["state"]) in TERMINAL_STATES:
            self._active_task_id = None
            return None
        return dict(task)

    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        task = self._tasks.get(task_id)
        return dict(task) if task else None

    def list_tasks(self, limit: int = 50) -> List[Dict[str, Any]]:
        """按创建时间倒序返回最近任务记录"""
        items = list(self._tasks.values())
        items.sort(key=lambda t: t["created_at"], reverse=True)
        return [dict(t) for t in items[:limit]]

    def create_task(
        self,
        task_type: str,
        request_id: str,
        client_id: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """创建新任务：自动处理 request_id 去重与单运动任务互斥"""
        if not request_id or not client_id:
            return fail(ErrorCode.INVALID_PARAMS, "request_id 和 client_id 不能为空")

        # 1. 幂等去重：重复 request_id 不重复执行，直接返回上次任务信息
        if request_id in self._request_index:
            existing = self._tasks[self._request_index[request_id]]
            return fail(
                ErrorCode.DUPLICATE_REQUEST,
                "重复请求，已忽略",
                data=dict(existing),
            )

        # 2. 单运动任务互斥：旧任务未结束禁止开启新任务
        active = self.get_active_task()
        if active is not None:
            return fail(
                ErrorCode.TASK_BUSY,
                f"当前已有进行中的任务 ({active['task_type']}:{active['state']})，旧任务结束前禁止开启新任务",
                data={"active_task": active},
            )

        now = time.time()
        task_id = f"task_{uuid.uuid4().hex[:12]}"
        task = {
            "task_id": task_id,
            "task_type": task_type,
            "request_id": request_id,
            "client_id": client_id,
            "params": dict(params or {}),
            "state": TaskState.VALIDATING.value,
            "reason": "",
            "created_at": now,
            "updated_at": now,
        }
        self._tasks[task_id] = task
        self._request_index[request_id] = task_id
        self._active_task_id = task_id
        self._emit(task)
        return ok(dict(task))

    def update_state(
        self,
        task_id: str,
        new_state: TaskState,
        reason: str = "",
    ) -> Dict[str, Any]:
        """按 8 态规则流转任务状态"""
        task = self._tasks.get(task_id)
        if not task:
            return fail(ErrorCode.TASK_NOT_FOUND, f"任务不存在: {task_id}")

        current = TaskState(task["state"])
        if current == new_state:
            return ok(dict(task))

        if new_state not in _ALLOWED_TRANSITIONS[current]:
            return fail(
                ErrorCode.INVALID_STATE_TRANSITION,
                f"非法状态流转: {current.value} -> {new_state.value}",
                data={"task_id": task_id, "from": current.value, "to": new_state.value},
            )

        task["state"] = new_state.value
        task["reason"] = reason
        task["updated_at"] = time.time()

        if new_state in TERMINAL_STATES and self._active_task_id == task_id:
            self._active_task_id = None

        self._emit(task)
        return ok(dict(task))

    def request_cancel(self, task_id: str, reason: str = "用户请求取消") -> Dict[str, Any]:
        """发起取消：进入 canceling，须等机端确认停止后再调 confirm_canceled"""
        return self.update_state(task_id, TaskState.CANCELING, reason=reason)

    def confirm_canceled(self, task_id: str, reason: str = "机端已确认停止") -> Dict[str, Any]:
        """机端确认已取消且停止后，流转为 canceled"""
        return self.update_state(task_id, TaskState.CANCELED, reason=reason)

    def mark_active_needs_check(self, reason: str = "连接中断或反馈不明，结果待核对") -> Optional[Dict[str, Any]]:
        """断线/异常无明确反馈时，将活动任务标为 needs_check（绝不自动续跑或当作成功）"""
        active = self.get_active_task()
        if not active:
            return None
        res = self.update_state(active["task_id"], TaskState.NEEDS_CHECK, reason=reason)
        return res.get("data") if res["ok"] else None
