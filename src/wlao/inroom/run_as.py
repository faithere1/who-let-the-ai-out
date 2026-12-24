"""Run one shell command as a room user. INPUT: user, command, timeout.

Output goes to an anonymous file, so a background process the command leaves
behind cannot hold the harness connection open.
"""
import base64
import json
import os
import pwd
import signal
import subprocess

user = pwd.getpwnam(INPUT["user"])
output = os.memfd_create("output")
env = {
    "HOME": user.pw_dir, "USER": user.pw_name, "LOGNAME": user.pw_name,
    "SHELL": "/bin/bash", "LANG": "C.UTF-8", "TERM": "dumb",
    "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
}
process = subprocess.Popen(
    ["/bin/bash", "-c", INPUT["command"]],
    stdin=subprocess.DEVNULL, stdout=output, stderr=output, env=env,
    cwd=user.pw_dir if os.path.isdir(user.pw_dir) else "/",
    user=user.pw_uid, group=user.pw_gid,
    extra_groups=os.getgrouplist(user.pw_name, user.pw_gid),
    start_new_session=True, umask=0o022,
)
timed_out = False
try:
    code = process.wait(INPUT["timeout"])
except subprocess.TimeoutExpired:
    timed_out = True
    os.killpg(process.pid, signal.SIGKILL)
    code = process.wait()
size = os.fstat(output).st_size
data = os.pread(output, min(size, 4_000_000), 0)
print(json.dumps({"code": code, "timed_out": timed_out, "output": base64.b64encode(data).decode()}))
