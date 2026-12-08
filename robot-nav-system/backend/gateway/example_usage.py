import asyncio

from gateway import Action, Event, RobotGateway


async def main():
    gw = RobotGateway(url="ws://10.192.1.2:5000")

    # 订阅统一事件（业务层不关心底层 notify_* 名字）
    gw.on_event(Event.ROBOT_INFO, lambda ev, data: print(f"[{ev}] 状态={data.get('status')} 电量={data.get('battery')}"))
    gw.on_event(Event.NAVI_POSE, lambda ev, data: print(f"[{ev}] 位姿={data}"))

    # 连接机器人并自动获取真实 accid
    accid = await gw.start()
    print("已连接机器人，自动获取 accid:", accid)

    try:
        # 1. 查询导航系统状态
        navi_status = await gw.call(Action.NAVI_SYSTEM_STATUS)
        print("导航状态:", navi_status)

        # 2. 开启楼梯模式（仅适用于双轮足形态）
        res = await gw.call(Action.BASE_STAIR_MODE, {"enable": True})
        print("开启楼梯模式响应:", res)

        # 3. 建图流程示例
        # await gw.call(Action.MAPPING_START)
        # preview = await gw.call(Action.MAPPING_PREVIEW_URL_GET)
        # await gw.call(Action.MAPPING_STOP)
        # await gw.call(Action.MAPPING_SAVE, {"map_name": "office_2f"})
    finally:
        await gw.stop()


if __name__ == "__main__":
    asyncio.run(main())
