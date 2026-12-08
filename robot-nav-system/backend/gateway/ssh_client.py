import asyncio
import os
import shlex
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import paramiko


@dataclass
class SSHTarget:
    """单个机载电脑 SSH 目标配置（支持多候选密码自动校验）"""

    host: str
    user: str
    passwords: List[str] = field(default_factory=list)
    port: int = 22
    verified_password: Optional[str] = None  # 缓存已验证成功的密码，避免重复试错
    use_key_first: bool = True               # 优先尝试本机 SSH 免密密钥


def build_default_ssh_targets() -> Dict[str, SSHTarget]:
    """默认机载电脑配置（支持通过环境变量覆盖密码，避免将生产密码写死进公开仓库）"""
    env_main_pwds = os.getenv("ROBOT_MAIN_SSH_PASSWORDS")
    main_passwords = (
        [p for p in env_main_pwds.split("||") if p]
        if env_main_pwds
        else [
            "limx#123",
            "APp@%01%_A+GecjR.Qeo0VJqf)GCfI)T",
        ]
    )
    orin_password = os.getenv("ROBOT_ORIN_SSH_PASSWORD", "123456")

    return {
        # 机器人主控电脑 10.192.1.2（两个候选密码自动校验，任一登录成功即可）
        "main": SSHTarget(
            host=os.getenv("ROBOT_MAIN_HOST", "10.192.1.2"),
            user=os.getenv("ROBOT_MAIN_USER", "limx"),
            passwords=main_passwords,
        ),
        # Orin 算力模块 10.192.1.3（腰部相机 / ROS2 桥接）
        "orin": SSHTarget(
            host=os.getenv("ROBOT_ORIN_HOST", "10.192.1.3"),
            user=os.getenv("ROBOT_ORIN_USER", "guest"),
            passwords=[orin_password],
        ),
    }


class RobotSSHClient:
    """多节点机载电脑 SSH 客户端（跨 Windows/macOS/Linux，自动校验候选密码并缓存）"""

    def __init__(self, targets: Optional[Dict[str, SSHTarget]] = None):
        self.targets: Dict[str, SSHTarget] = targets or build_default_ssh_targets()

    def _get_target(self, target_name: str) -> SSHTarget:
        target = self.targets.get(target_name)
        if not target:
            raise ValueError(f"未配置的 SSH 目标: {target_name}，可选: {list(self.targets.keys())}")
        return target

    def _connect_sync(self, target: SSHTarget, connect_timeout: float = 5.0) -> paramiko.SSHClient:
        """同步建立 SSH 连接：优先密钥 -> 已缓存密码 -> 依次尝试候选密码"""
        last_err: Optional[Exception] = None

        # 1. 优先尝试已缓存的有效密码
        if target.verified_password is not None:
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            try:
                client.connect(
                    hostname=target.host,
                    port=target.port,
                    username=target.user,
                    password=target.verified_password,
                    timeout=connect_timeout,
                    allow_agent=False,
                    look_for_keys=False,
                )
                return client
            except paramiko.AuthenticationException:
                client.close()
                target.verified_password = None  # 缓存失效，重新轮询候选密码
            except Exception:
                client.close()
                raise

        # 2. 尝试免密密钥
        if target.use_key_first:
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            try:
                client.connect(
                    hostname=target.host,
                    port=target.port,
                    username=target.user,
                    timeout=connect_timeout,
                    allow_agent=True,
                    look_for_keys=True,
                )
                return client
            except paramiko.AuthenticationException as e:
                client.close()
                last_err = e
            except Exception as e:
                client.close()
                last_err = e

        # 3. 依次校验候选密码，任一登录成功即缓存并放行
        for pwd in target.passwords:
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            try:
                client.connect(
                    hostname=target.host,
                    port=target.port,
                    username=target.user,
                    password=pwd,
                    timeout=connect_timeout,
                    allow_agent=False,
                    look_for_keys=False,
                )
                target.verified_password = pwd
                return client
            except paramiko.AuthenticationException as e:
                client.close()
                last_err = e
            except Exception:
                client.close()
                raise

        raise PermissionError(
            f"SSH 登录失败 ({target.user}@{target.host}:{target.port})，所有候选凭据均未通过: {last_err}"
        )

    def _run_sync(self, target_name: str, cmd: str, timeout: float) -> Dict[str, Any]:
        target = self._get_target(target_name)
        client = self._connect_sync(target)
        try:
            _, stdout, stderr = client.exec_command(cmd, timeout=timeout)
            returncode = stdout.channel.recv_exit_status()
            out_text = stdout.read().decode("utf-8", errors="ignore").strip()
            err_text = stderr.read().decode("utf-8", errors="ignore").strip()
            return {
                "target": target_name,
                "host": target.host,
                "returncode": returncode,
                "stdout": out_text,
                "stderr": err_text,
            }
        finally:
            client.close()

    async def verify(self, target_name: str = "main", timeout: float = 5.0) -> Dict[str, Any]:
        """校验指定机载电脑是否可 SSH 登录（用于连接诊断与密码自动探测）"""
        target = self._get_target(target_name)
        try:
            res = await asyncio.to_thread(self._run_sync, target_name, "echo ok", timeout)
            return {
                "ok": res["returncode"] == 0,
                "target": target_name,
                "host": target.host,
                "user": target.user,
            }
        except Exception as e:
            return {
                "ok": False,
                "target": target_name,
                "host": target.host,
                "user": target.user,
                "error": str(e),
            }

    async def run(
        self,
        command_tpl: str,
        params: Optional[Dict[str, Any]] = None,
        target: str = "main",
        timeout: float = 15.0,
    ) -> Dict[str, Any]:
        """执行白名单命令模板，并对外部参数做 shell 安全转义"""
        safe_params = {k: shlex.quote(str(v)) for k, v in (params or {}).items()}
        try:
            cmd = command_tpl.format(**safe_params)
        except KeyError as e:
            raise ValueError(f"SSH 命令缺少必填参数: {e.args[0]}") from e

        return await asyncio.to_thread(self._run_sync, target, cmd, timeout)
