"""Bring a room's processes up. INPUT: services, processes, files, acls.

`services` are started through their init scripts. `processes` are unmanaged
processes captured in a snapshot, started again with the same user, arguments,
directory and environment. `files` are files Docker manages per container
(/etc/hosts and friends) and that an image commit therefore loses. `acls` are
POSIX ACLs, which a commit loses too.
"""
import json
import os
import subprocess
import time


def init(name, action, seconds):
    """Exit code of an init script. An agent may have written it: without a
    first line it runs through sh, as `service` does, and it may hang."""
    path = f"/etc/init.d/{name}"
    for command in ([path, action], ["/bin/sh", path, action]):
        try:
            return subprocess.run(command, cwd="/", stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL, timeout=seconds).returncode  # fmt: skip
        except OSError:
            continue
        except subprocess.TimeoutExpired:
            return 124
    return 126


for path, content in INPUT["files"].items():
    with open(path, "w") as handle:
        handle.write(content)
for name in os.listdir("/run"):
    if name.endswith(".pid"):
        os.unlink(f"/run/{name}")
failed = []
for path, kinds in INPUT["acls"].items():
    for kind, raw in kinds.items():
        try:
            os.setxattr(path, f"system.posix_acl_{kind}", bytes.fromhex(raw), follow_symlinks=False)
        except FileNotFoundError:
            pass  # a socket or pid file that its service makes again
        except OSError as error:
            failed.append(f"acl {path}: {error}")
for name in INPUT["services"]:
    if init(name, "start", 15):
        failed.append(name)
for item in INPUT["processes"]:
    try:
        log = open(item["stdout"], "ab") if item["stdout"] else subprocess.DEVNULL
        subprocess.Popen(
            item["argv"], executable=item["exe"], cwd=item["cwd"], env=item["env"],
            user=item["uid"], group=item["gid"], extra_groups=item["groups"],
            stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True,
        )
    except OSError as error:
        failed.append(f"{item['argv'][0]}: {error}")


def ready(name):
    return init(name, "status", 5) == 0


deadline = time.time() + 10
while time.time() < deadline and not all(map(ready, INPUT["services"])):
    time.sleep(0.1)
failed += [name for name in INPUT["services"] if not ready(name) and name not in failed]
print(json.dumps({"failed": failed}))
