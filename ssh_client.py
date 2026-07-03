"""
SSH client for executing Python scripts directly on a ScienceLogic SL1 appliance.
"""
import os
import paramiko


class SSHError(Exception):
    """Raised when an SSH operation fails."""


class SL1SSHClient:
    """SSH client for running scripts on the SL1 appliance."""

    def __init__(self, host=None, port=None, username=None, password=None,
                 key_path=None, python_path=None, timeout=30):
        self.host = host or os.getenv("SL1_SSH_HOST", "")
        self.port = int(port or os.getenv("SL1_SSH_PORT", "22"))
        self.username = username or os.getenv("SL1_SSH_USER", "")
        self.password = password or os.getenv("SL1_SSH_PASS", "")
        self.key_path = key_path or os.getenv("SL1_SSH_KEY_PATH", "")
        self.python_path = (
            python_path
            or os.getenv("SL1_PYTHON_PATH", "/opt/em7/bin/python3")
        )
        self.timeout = timeout

        if not self.host or not self.username:
            raise SSHError(
                "SSH settings are missing. Set SL1_SSH_HOST and SL1_SSH_USER "
                "(plus SL1_SSH_PASS or SL1_SSH_KEY_PATH) in your .env file."
            )

    def _connect(self):
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        connect_kwargs = {
            "hostname": self.host,
            "port": self.port,
            "username": self.username,
            "timeout": self.timeout,
        }
        if self.key_path:
            connect_kwargs["key_filename"] = self.key_path
        elif self.password:
            connect_kwargs["password"] = self.password
        else:
            raise SSHError(
                "No SSH authentication method configured. "
                "Set either SL1_SSH_PASS or SL1_SSH_KEY_PATH."
            )
        client.connect(**connect_kwargs)
        return client

    def run_script(self, script: str, timeout: int = 120) -> dict:
        client = self._connect()
        try:
            command = f"{self.python_path} - <<'__SL1_SCRIPT__'\n{script}\n__SL1_SCRIPT__"
            stdin, stdout, stderr = client.exec_command(command, timeout=timeout)
            exit_code = stdout.channel.recv_exit_status()
            out = stdout.read().decode("utf-8", errors="replace")
            err = stderr.read().decode("utf-8", errors="replace")
            return {"exit_code": exit_code, "stdout": out, "stderr": err}
        finally:
            client.close()
