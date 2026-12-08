# Robot Gateway 网关层

## 目录说明

- `actions.py`：统一 `Action` / `Event` 契约（其他业务文件只引用这里）
- `sdk_registry.py`：厂家 SDK 整块报文映射表 + SSH 白名单命令模板（改 SDK/通道只改此文件）
- `ws_client.py`：WebSocket 通信层（连接 `ws://10.192.1.2:5000`，自动从推送中捕获 `accid` 和 `robot_info`）
- `ssh_client.py`：多节点 SSH 客户端（基于 paramiko 跨平台，支持 `main` `limx@10.192.1.2` 双候选密码自动校验并缓存，以及 `orin` `guest@10.192.1.3`）
- `dispatcher.py`：网关统一入口 `RobotGateway`（按 `channel` 自动路由到 WS 或 SSH）
- `example_usage.py`：调用示例

## 安装依赖

```bash
pip install -r requirements.txt
```

## 快速调用

```python
from gateway import Action, RobotGateway

gw = RobotGateway(url="ws://10.192.1.2:5000")
await gw.start()  # 自动获取真实 accid
await gw.call(Action.BASE_STAIR_MODE, {"enable": True})
await gw.stop()
```

## 厂家改 SDK 时怎么替换

只打开 `sdk_registry.py`：
1. 找到对应的 `Action.XXX`；
2. 直接把厂家新文档里的整块 JSON 贴进 `payload`；
3. 需要动态传参的字段改成 `"${参数名}"`，`accid`/`timestamp`/`guid` 均无需手动改。
