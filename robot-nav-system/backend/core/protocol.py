from enum import Enum
from typing import Any, Dict


class ErrorCode(str, Enum):
    """全系统统一错误码"""

    OK = "OK"
    INVALID_PARAMS = "INVALID_PARAMS"                # 参数不合法（如非法 map_name）
    NO_CONTROL_LEASE = "NO_CONTROL_LEASE"            # 当前端无控制权
    MANUAL_TAKEOVER = "MANUAL_TAKEOVER"              # 人工接管中，禁止软件端抢权
    TASK_BUSY = "TASK_BUSY"                          # 已有运行中的运动任务
    TASK_NOT_FOUND = "TASK_NOT_FOUND"                # 任务不存在
    INVALID_STATE_TRANSITION = "INVALID_STATE_TRANSITION"  # 非法任务状态流转
    DUPLICATE_REQUEST = "DUPLICATE_REQUEST"          # 重复 request_id
    ROBOT_OFFLINE = "ROBOT_OFFLINE"                  # 机器人离线或心跳超时
    LOCALIZATION_INVALID = "LOCALIZATION_INVALID"    # 定位无效
    POSE_EXPIRED = "POSE_EXPIRED"                    # 位姿超过 3 秒未更新
    MAP_LOCKED = "MAP_LOCKED"                        # 任务执行中禁止换图/修图/改点
    TIMEOUT = "TIMEOUT"                              # 指令超时（结果待核对）
    ROBOT_ERROR = "ROBOT_ERROR"                      # 机器人底层返回失败


def ok(data: Any = None, message: str = "ok") -> Dict[str, Any]:
    """统一成功返回格式"""
    return {
        "ok": True,
        "code": ErrorCode.OK.value,
        "message": message,
        "data": data,
    }


def fail(code: ErrorCode, message: str, data: Any = None) -> Dict[str, Any]:
    """统一失败返回格式"""
    return {
        "ok": False,
        "code": code.value,
        "message": message,
        "data": data,
    }
