from .actions import Action, Event

# ==============================================================================
# 整块报文模板映射表（与厂家文档结构一致，厂家修改 SDK 时只需修改本文件）
#
# 说明：
#   1. 默认 channel="ws"，直接原样复制厂家文档示例 JSON 到 payload；
#      发送前网关会自动把 payload["accid"] 替换为连接机器人后捕获到的真实 accid。
#   2. 动态业务参数用 "${参数名}" 占位（必填），"${参数名?}" 为可选参数（未传或 None 时自动省略该字段），
#      渲染时自动保留原始类型 (bool/int/float/list/str)。
#   3. response_title 为 None 表示高频指令，发送后不等待回包。
#   4. 绕过 SDK 直接 SSH 控制机载电脑程序时，配置 channel="ssh" + target("main"/"orin") + command 模板：
#        Action.XXX: {
#            "channel": "ssh",
#            "target": "main",  # "main"=limx@10.192.1.2, "orin"=guest@10.192.1.3
#            "timeout": 15.0,
#            "command": "systemctl restart your-service",  # 动态参数用 {param}
#        }
# ==============================================================================

SDK_TEMPLATES = {
    # ======================== 文档1：移动操作模式 ========================

    # 设置分离运控模式
    Action.MOTION_MODE_SEPARATED: {
        "response_title": "response_yg_set_control_mode",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_yg_set_control_mode",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"mode": "separated"},
        },
    },

    # 设置全身运控模式
    Action.MOTION_MODE_WHOLE_BODY: {
        "response_title": "response_yg_set_control_mode",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_yg_set_control_mode",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"mode": "wbt"},
        },
    },

    # 跪下（仅限轮足形态、分离运控模式）
    Action.ROBOT_KNEEL: {
        "response_title": "response_wf_stand_kneel",
        "timeout": 15.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_wf_stand_kneel",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"action": "kneel"},
        },
    },

    # 站起（仅限轮足形态、分离运控模式）
    Action.ROBOT_STAND: {
        "response_title": "response_wf_stand_kneel",
        "timeout": 15.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_wf_stand_kneel",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"action": "stand"},
        },
    },

    # 机身俯仰调节 - 指定绝对位置（分离运控模式）
    Action.ROBOT_HEAD_PITCH_SET: {
        "response_title": "response_adjust_head_pitch",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_adjust_head_pitch",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"pitch": "${pitch}"},  # 0.0 ~ 0.5
        },
    },

    # 机身俯仰调节 - 方向控制抬头/低头（分离运控模式）
    Action.ROBOT_HEAD_PITCH_MOVE: {
        "response_title": "response_adjust_head_pitch",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_adjust_head_pitch",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"direction": "${direction}"},  # 1: 抬头, -1: 低头
        },
    },

    # 机身俯仰调节 - 回零复位（分离运控模式）
    Action.ROBOT_HEAD_PITCH_RESET: {
        "response_title": "response_adjust_head_pitch",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_adjust_head_pitch",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"reset": True},
        },
    },

    # ======================== 文档1：机械臂 & 夹爪 ========================

    # 机械臂关节空间运动 MoveJ（仅适用于分离运控模式）
    Action.ARM_MOVE_JOINT: {
        "response_title": "response_yg_movej",
        "timeout": 10.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_yg_movej",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"q": "${q}", "time": "${time}"},
        },
    },

    # 机械臂笛卡尔空间运动 MoveP（仅适用于分离运控模式）
    Action.ARM_MOVE_POSE: {
        "response_title": "response_yg_movep",
        "timeout": 10.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_yg_movep",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"pos": "${pos}", "speed": "${speed}"},
        },
    },

    # 机械臂实时关节伺服控制 ServoJ（分离/全身运控模式均适用，推荐 300Hz）
    Action.ARM_SERVO_JOINT: {
        "response_title": None,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_yg_servoj",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"q": "${q}"},
        },
    },

    # 机械臂实时末端位姿伺服控制 ServoP（分离/全身运控模式均适用，推荐 300Hz）
    Action.ARM_SERVO_POSE: {
        "response_title": None,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_yg_servop",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"pos": "${pos}"},
        },
    },

    # 获取机械臂末端位姿（分离/全身运控模式均适用）
    Action.ARM_POSE_GET: {
        "response_title": "response_get_yg_arm_pose",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_get_yg_arm_pose",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 获取机械臂关节状态（分离/全身运控模式均适用）
    Action.ARM_STATE_GET: {
        "response_title": "response_get_yg_arm_state",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_get_yg_arm_state",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 二指夹爪控制（控制开度与最大抓取力）
    Action.GRIPPER_COMMAND: {
        "response_title": "response_set_yg_claw_cmd",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_set_yg_claw_cmd",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"position": "${position}", "max_effort": "${max_effort}"},
        },
    },

    # 获取二指夹爪状态信息
    Action.GRIPPER_STATE_GET: {
        "response_title": "response_get_yg_claw_state",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_get_yg_claw_state",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # ======================== 文档1：感知拓展套件（建图/地图/定位/导航） ========================

    # 查询导航系统状态（返回 idle / Mapping / Localization / Navigation）
    Action.NAVI_SYSTEM_STATUS: {
        "response_title": "response_navi_system_status",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_navi_system_status",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 开始建图（需处于导航系统 idle 状态）
    Action.MAPPING_START: {
        "response_title": "response_start_navi_mapping",
        "timeout": 15.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_start_navi_mapping",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 查询建图初始化结果（发起开始建图后轮询）
    Action.MAPPING_INIT_RESULT_GET: {
        "response_title": "response_get_navi_mapping_init_result",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_get_navi_mapping_init_result",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 停止建图（需处于 Mapping 状态）
    Action.MAPPING_STOP: {
        "response_title": "response_stop_navi_mapping",
        "timeout": 15.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_stop_navi_mapping",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 保存地图（建图完成后保存为指定地图名称）
    Action.MAPPING_SAVE: {
        "response_title": "response_save_navi_map",
        "timeout": 30.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_save_navi_map",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"map_name": "${map_name}"},
        },
    },

    # 获取当前建图实时预览 URL（返回 HTTP 图片地址，建议刷新频率 <= 1Hz）
    Action.MAPPING_PREVIEW_URL_GET: {
        "response_title": "response_get_navi_mapping_url",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_get_navi_mapping_url",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 获取地图列表
    Action.MAP_LIST: {
        "response_title": "response_get_navi_map_list",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_get_navi_map_list",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 删除指定地图
    Action.MAP_DELETE: {
        "response_title": "response_delete_navi_map",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_delete_navi_map",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"map_name": "${map_name}"},
        },
    },

    # 重置占用栅格地图
    Action.MAP_OCCUPANCY_RESET: {
        "response_title": "response_reset_navi_map",
        "timeout": 10.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_reset_navi_map",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"map_name": "${map_name}"},
        },
    },

    # 重命名地图
    Action.MAP_RENAME: {
        "response_title": "response_rename_navi_map",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_rename_navi_map",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {
                "old_map_name": "${old_map_name}",
                "new_map_name": "${new_map_name}",
            },
        },
    },

    # 激活指定地图（用于定位/导航前切换当前地图）
    Action.MAP_ACTIVATE: {
        "response_title": "response_active_navi_map",
        "timeout": 10.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_active_navi_map",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"map_name": "${map_name}"},
        },
    },

    # 获取指定地图详细信息
    Action.MAP_INFO_GET: {
        "response_title": "response_navi_map_info",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_navi_map_info",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"map_name": "${map_name}"},
        },
    },

    # 开始定位（自动重定位）
    Action.LOCALIZATION_AUTO_RELOCATE: {
        "response_title": "response_set_navi_auto_relocation",
        "timeout": 15.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_set_navi_auto_relocation",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 停止定位
    Action.LOCALIZATION_STOP: {
        "response_title": "response_stop_navi_localization",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_stop_navi_localization",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 设置巡航速度档位
    Action.NAVI_SPEED_GEAR_SET: {
        "response_title": "response_set_navi_speed_gear",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_set_navi_speed_gear",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"gear": "${gear}"},  # "low" | "medium" | "high"
        },
    },

    # 下发导航目标点
    Action.NAVI_GOAL_SET: {
        "response_title": "response_set_navi_goal_waypoint",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_set_navi_goal_waypoint",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {"x": "${x}", "y": "${y}", "yaw": "${yaw}"},
        },
    },

    # 取消当前导航任务
    Action.NAVI_GOAL_CANCEL: {
        "response_title": "response_cancel_navi_goal",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_cancel_navi_goal",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 查询导航子状态
    Action.NAVI_STATUS_GET: {
        "response_title": "response_get_navi_status",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_get_navi_status",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # ======================== 文档2（3.8）：双足/双轮足协议接口 ========================

    # 切换起立状态（适用于双足/双轮足形态）
    Action.BASE_STAND_MODE: {
        "response_title": "response_stand_mode",
        "timeout": 15.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_stand_mode",
            "timestamp": 1672373633989,
            "guid": "746d937cd8094f6a98c9577aaf213d98",
            "data": {},
        },
    },

    # 切换行走状态（适用于双足/双轮足形态）
    Action.BASE_WALK_MODE: {
        "response_title": "response_walk_mode",
        "timeout": 10.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_walk_mode",
            "timestamp": 1672373633989,
            "guid": "746d937cd8094f6a98c9577aaf213d98",
            "data": {},
        },
    },

    # 控制行走速度（适用于双足/双轮足形态，无响应包，高频下发）
    Action.BASE_TWIST: {
        "response_title": None,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_twist",
            "timestamp": 1672373633989,
            "guid": "746d937cd8094f6a98c9577aaf213d98",
            "data": {"x": "${x}", "y": "${y}", "z": "${z}"},
        },
    },

    # 调整机器身高（适用于双足/双轮足形态）
    Action.BASE_HEIGHT_ADJUST: {
        "response_title": "response_base_height",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_base_height",
            "timestamp": 1672373633989,
            "guid": "746d937cd8094f6a98c9577aaf213d98",
            "data": {"direction": "${direction}"},  # 1: 升高, -1: 降低
        },
    },

    # 蹲下（适用于双足/双轮足形态）
    Action.BASE_SITDOWN: {
        "response_title": "response_sitdown",
        "timeout": 15.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_sitdown",
            "timestamp": 1672373633989,
            "guid": "746d937cd8094f6a98c9577aaf213d98",
            "data": {},
        },
    },

    # 开启楼梯模式（仅适用于双轮足形态）
    Action.BASE_STAIR_MODE: {
        "response_title": "response_stair_mode",
        "timeout": 5.0,
        "payload": {
            "accid": "WF_TRON2A_001",
            "title": "request_stair_mode",
            "timestamp": 1672373633989,
            "guid": "746d937cd8094f6a98c9577aaf213d98",
            "data": {"enable": "${enable}"},  # true: 开启楼梯模式, false: 关闭楼梯模式
        },
    },

    # 紧急停止（适用于双足/双轮足形态）
    Action.BASE_EMERGENCY_STOP: {
        "response_title": "response_emgy_stop",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_emgy_stop",
            "timestamp": 1672373633989,
            "guid": "746d937cd8094f6a98c9577aaf213d98",
            "data": {},
        },
    },

    # 开启/关闭 IMU 数据推送（适用于双足/双轮足形态）
    Action.BASE_IMU_ENABLE: {
        "response_title": "response_enable_imu",
        "timeout": 5.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_enable_imu",
            "timestamp": 1672373633989,
            "guid": "746d937cd8094f6a98c9577aaf213d98",
            "data": {"enable": "${enable}"},  # true: 开启 IMU 推送, false: 关闭
        },
    },

    # 摔倒恢复（适用于双足/双轮足形态）
    Action.BASE_RECOVER: {
        "response_title": "response_recover",
        "timeout": 15.0,
        "payload": {
            "accid": "SF_TRON2A_001",
            "title": "request_recover",
            "timestamp": 1672373633989,
            "guid": "746d937cd8094f6a98c9577aaf213d98",
            "data": {},
        },
    },

    # ======================== 文档2（3.10）：双轮足回充基座接口 ========================

    # 扫描充电桩（仅适用于双轮足形态 WF）
    Action.DOCK_SCAN: {
        "response_title": "response_scan_docks",
        "timeout": 20.0,
        "payload": {
            "accid": "WF_TRON2A_001",
            "title": "request_scan_docks",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 查询完整回充状态（只读，免开发者模式）
    Action.DOCK_STATUS_GET: {
        "response_title": "response_get_docking_status",
        "timeout": 5.0,
        "payload": {
            "accid": "WF_TRON2A_001",
            "title": "request_get_docking_status",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 开始回充（仅适用于双轮足形态 WF；dock_id 可选，不传则对接搜索到的第一个基座）
    Action.DOCK_START: {
        "response_title": "response_start_docking",
        "timeout": 15.0,
        "payload": {
            "accid": "WF_TRON2A_001",
            "title": "request_start_docking",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {
                "dock_id": "${dock_id?}",  # 可选 int，未传时自动发 data: {}
            },
        },
    },

    # 取消回充 / 取消下桩（仅适用于双轮足形态 WF）
    Action.DOCK_CANCEL: {
        "response_title": "response_cancel_docking",
        "timeout": 10.0,
        "payload": {
            "accid": "WF_TRON2A_001",
            "title": "request_cancel_docking",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # 下桩（仅适用于双轮足形态 WF）
    Action.DOCK_UNDOCK: {
        "response_title": "response_undock",
        "timeout": 15.0,
        "payload": {
            "accid": "WF_TRON2A_001",
            "title": "request_undock",
            "guid": "d2c6521699e035949c9276cb17b62bdb",
            "timestamp": 1762771300000,
            "data": {},
        },
    },

    # ======================== 文档2（4.4）：腰部相机（Orin 10.192.1.3 SSH） ========================

    # 启动腰部相机 MROS-ROS2 桥接（后台常驻，转发 /tron2/color 话题，适用于 Orin 10.192.1.3）
    Action.CAMERA_WAIST_BRIDGE_START: {
        "channel": "ssh",
        "target": "orin",
        "timeout": 15.0,
        "command": (
            "bash -lc '"
            "export MROS_IP_LIST={mros_ip_list} && "
            "source /opt/ros/humble/setup.bash && "
            "source /opt/limxdynamics/ros2-bridger/aarch64/humble/install/setup.bash && "
            "pkill -f mrosbridger.launch.py >/dev/null 2>&1 || true; "
            "nohup ros2 launch mrosbridger mrosbridger.launch.py > /tmp/mrosbridger.log 2>&1 < /dev/null & "
            "sleep 1 && pgrep -af mrosbridger.launch.py"
            "'"
        ),
    },

    # 停止腰部相机 MROS-ROS2 桥接（适用于 Orin 10.192.1.3）
    Action.CAMERA_WAIST_BRIDGE_STOP: {
        "channel": "ssh",
        "target": "orin",
        "timeout": 10.0,
        "command": "pkill -f mrosbridger.launch.py || true",
    },

    # 检查腰部相机桥接进程与 /tron2/color 话题状态（适用于 Orin 10.192.1.3）
    Action.CAMERA_WAIST_BRIDGE_STATUS: {
        "channel": "ssh",
        "target": "orin",
        "timeout": 10.0,
        "command": (
            "bash -lc '"
            "source /opt/ros/humble/setup.bash && "
            "pgrep -af mrosbridger.launch.py && "
            "ros2 topic list | grep -x /tron2/color"
            "'"
        ),
    },
}

# ==============================================================================
# 机器人主动推送 notify_* -> 内部统一事件名
# ==============================================================================
NOTIFY_EVENT_MAP = {
    # 机器人基本信息每秒上报（含 accid / 电量 / 运行状态）
    "notify_robot_info": Event.ROBOT_INFO,
    # 导航位姿主动推送（文档1）
    "notify_navi_pose": Event.NAVI_POSE,
    # 起立结果推送（文档2 3.8）
    "notify_stand_mode": Event.BASE_STAND_MODE,
    # 切换行走结果推送（文档2 3.8）
    "notify_walk_mode": Event.BASE_WALK_MODE,
    # 行走控制异常推送（文档2 3.8）
    "notify_twist": Event.BASE_TWIST,
    # 蹲下结果推送（文档2 3.8）
    "notify_sitdown": Event.BASE_SITDOWN,
    # 摔倒恢复结果推送（文档2 3.8）
    "notify_recover": Event.BASE_RECOVER,
    # IMU 实时数据推送（文档2 3.8）
    "notify_imu": Event.BASE_IMU,
}
