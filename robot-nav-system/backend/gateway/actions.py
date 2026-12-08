class Action:
    """网关统一动作契约（业务层唯一依赖，不随厂家 SDK 变化）

    调用方式：
        res = await gw.call(Action.XXX, params={...})
    注意：
        无入参的接口直接调用 await gw.call(Action.XXX) 即可。
    """

    # ========= 文档1：移动操作模式 =========
    # 设置分离运控模式 | 入参: 无
    MOTION_MODE_SEPARATED = "motion.mode.separated"
    # 设置全身运控模式 | 入参: 无
    MOTION_MODE_WHOLE_BODY = "motion.mode.whole_body"
    # 跪下（仅限轮足形态、分离运控模式） | 入参: 无
    ROBOT_KNEEL = "robot.kneel"
    # 站起（仅限轮足形态、分离运控模式） | 入参: 无
    ROBOT_STAND = "robot.stand"
    # 机身俯仰调节 - 指定绝对位置（分离运控模式） | 入参: {"pitch": float (0.0~0.5)}
    ROBOT_HEAD_PITCH_SET = "robot.head_pitch.set"
    # 机身俯仰调节 - 方向控制抬头/低头（分离运控模式） | 入参: {"direction": int (1抬头 / -1低头)}
    ROBOT_HEAD_PITCH_MOVE = "robot.head_pitch.move"
    # 机身俯仰调节 - 回零复位（分离运控模式） | 入参: 无
    ROBOT_HEAD_PITCH_RESET = "robot.head_pitch.reset"

    # ========= 文档1：机械臂 & 夹爪 =========
    # 机械臂关节空间运动 MoveJ（仅分离运控模式） | 入参: {"q": list[float], "time": float}
    ARM_MOVE_JOINT = "arm.move_joint"
    # 机械臂笛卡尔空间运动 MoveP（仅分离运控模式） | 入参: {"pos": list[float]([x,y,z,qw,qx,qy,qz]), "speed": float}
    ARM_MOVE_POSE = "arm.move_pose"
    # 机械臂实时关节伺服 ServoJ（分离/全身均适用，高频300Hz，无回包） | 入参: {"q": list[float]}
    ARM_SERVO_JOINT = "arm.servo_joint"
    # 机械臂实时末端位姿伺服 ServoP（分离/全身均适用，高频300Hz，无回包） | 入参: {"pos": list[float]([x,y,z,qw,qx,qy,qz])}
    ARM_SERVO_POSE = "arm.servo_pose"
    # 获取机械臂末端位姿（分离/全身均适用） | 入参: 无
    ARM_POSE_GET = "arm.pose.get"
    # 获取机械臂关节状态（位置/速度/力矩，分离/全身均适用） | 入参: 无
    ARM_STATE_GET = "arm.state.get"
    # 二指夹爪控制 | 入参: {"position": float, "max_effort": float}
    GRIPPER_COMMAND = "gripper.command"
    # 获取二指夹爪状态信息 | 入参: 无
    GRIPPER_STATE_GET = "gripper.state.get"

    # ========= 文档1：感知、建图、地图、定位、导航 =========
    # 查询导航系统状态（返回 idle / Mapping / Localization / Navigation） | 入参: 无
    NAVI_SYSTEM_STATUS = "navigation.system.status"

    # 开始建图（需导航系统处于 idle 状态） | 入参: 无
    MAPPING_START = "mapping.start"
    # 查询建图初始化结果（发起开始建图后轮询） | 入参: 无
    MAPPING_INIT_RESULT_GET = "mapping.init_result.get"
    # 停止建图（需处于 Mapping 状态） | 入参: 无
    MAPPING_STOP = "mapping.stop"
    # 保存地图（禁止含 /、\、.. 等非法字符） | 入参: {"map_name": str}
    MAPPING_SAVE = "mapping.save"
    # 获取当前建图预览图 HTTP URL（建议刷新频率 <= 1Hz） | 入参: 无
    MAPPING_PREVIEW_URL_GET = "mapping.preview_url.get"

    # 获取地图列表 | 入参: 无
    MAP_LIST = "map.list"
    # 删除指定地图 | 入参: {"map_name": str}
    MAP_DELETE = "map.delete"
    # 重置占用栅格地图 | 入参: {"map_name": str}
    MAP_OCCUPANCY_RESET = "map.occupancy.reset"
    # 重命名地图 | 入参: {"old_map_name": str, "new_map_name": str}
    MAP_RENAME = "map.rename"
    # 激活指定地图（定位/导航前切换地图） | 入参: {"map_name": str}
    MAP_ACTIVATE = "map.activate"
    # 获取指定地图详细信息 | 入参: {"map_name": str}
    MAP_INFO_GET = "map.info.get"

    # 开始定位（自动重定位） | 入参: 无
    LOCALIZATION_AUTO_RELOCATE = "localization.auto_relocate"
    # 停止定位 | 入参: 无
    LOCALIZATION_STOP = "localization.stop"

    # 设置巡航速度档位 | 入参: {"gear": str ("low" | "medium" | "high")}
    NAVI_SPEED_GEAR_SET = "navigation.speed_gear.set"
    # 下发导航目标点 | 入参: {"x": float, "y": float, "yaw": float}
    NAVI_GOAL_SET = "navigation.goal.set"
    # 取消当前导航任务 | 入参: 无
    NAVI_GOAL_CANCEL = "navigation.goal.cancel"
    # 查询导航子状态 | 入参: 无
    NAVI_STATUS_GET = "navigation.status.get"

    # ========= 文档2（3.8）：双足/双轮足底盘运控 =========
    # 切换起立状态（双足/双轮足） | 入参: 无
    BASE_STAND_MODE = "base.stand_mode"
    # 切换行走状态（双足/双轮足） | 入参: 无
    BASE_WALK_MODE = "base.walk_mode"
    # 控制行走速度（双足/双轮足，高频下发，无回包） | 入参: {"x": float, "y": float, "z": float}
    BASE_TWIST = "base.twist"
    # 调整机器身高（双足/双轮足） | 入参: {"direction": int (1升高 / -1降低)}
    BASE_HEIGHT_ADJUST = "base.height.adjust"
    # 蹲下（双足/双轮足） | 入参: 无
    BASE_SITDOWN = "base.sitdown"
    # 开启/关闭楼梯模式（仅适用于双轮足形态） | 入参: {"enable": bool (True开启 / False关闭)}
    BASE_STAIR_MODE = "base.stair_mode"
    # 紧急停止（双足/双轮足，最高优先级） | 入参: 无
    BASE_EMERGENCY_STOP = "base.emergency_stop"
    # 开启/关闭 IMU 数据推送（双足/双轮足） | 入参: {"enable": bool}
    BASE_IMU_ENABLE = "base.imu.enable"
    # 摔倒恢复（双足/双轮足） | 入参: 无
    BASE_RECOVER = "base.recover"

    # ========= 文档2（3.10）：双轮足回充基座接口 =========
    # 扫描充电桩（仅双轮足 WF，返回可用 dock_id 列表） | 入参: 无
    DOCK_SCAN = "dock.scan"
    # 查询完整回充状态（只读，含 phase / dock_id / battery_percent / charging_confirmed 等） | 入参: 无
    DOCK_STATUS_GET = "dock.status.get"
    # 开始回充（仅双轮足 WF） | 入参: 无 或 {"dock_id": int}（不传则对接搜索到的第一个基座）
    DOCK_START = "dock.start"
    # 取消回充 / 取消下桩（仅双轮足 WF） | 入参: 无
    DOCK_CANCEL = "dock.cancel"
    # 下桩（仅双轮足 WF） | 入参: 无
    DOCK_UNDOCK = "dock.undock"

    # ========= 文档2（4.4）：腰部相机（Orin 10.192.1.3 SSH 通道） =========
    # 启动腰部相机 MROS-ROS2 桥接（后台常驻，话题 /tron2/color） | 入参: {"mros_ip_list": str (如 "10.192.1.2")}
    CAMERA_WAIST_BRIDGE_START = "camera.waist.bridge.start"
    # 停止腰部相机 MROS-ROS2 桥接 | 入参: 无
    CAMERA_WAIST_BRIDGE_STOP = "camera.waist.bridge.stop"
    # 检查腰部相机桥接进程与 /tron2/color 话题状态 | 入参: 无
    CAMERA_WAIST_BRIDGE_STATUS = "camera.waist.bridge.status"


class Event:
    """机器人主动推送的统一事件名（屏蔽厂家 notify_* 名称）

    订阅方式：
        gw.on_event(Event.XXX, lambda event_name, data: ...)
    """

    # 机器人基本信息每秒上报 | data: {"accid", "sw_version", "imu", "camera", "motor", "battery", "status"}
    ROBOT_INFO = "event.robot.info"
    # 导航实时位姿推送 | data: {"x", "y", "yaw", "frame_id", "stamp"}
    NAVI_POSE = "event.navigation.pose"
    # 起立过程结果推送 | data: {"result": "success" | ...}
    BASE_STAND_MODE = "event.base.stand_mode"
    # 切换行走过程结果推送 | data: {"result": "success" | ...}
    BASE_WALK_MODE = "event.base.walk_mode"
    # 行走控制异常推送 | data: {"result": "fail_motor" | ...}
    BASE_TWIST = "event.base.twist"
    # 蹲下过程结果推送 | data: {"result": "success" | ...}
    BASE_SITDOWN = "event.base.sitdown"
    # 摔倒恢复结果推送 | data: {"result": "success" | ...}
    BASE_RECOVER = "event.base.recover"
    # IMU 实时数据推送 | data: {"euler": [...], "acc": [...], "gyro": [...], "quat": [...]}
    BASE_IMU = "event.base.imu"
