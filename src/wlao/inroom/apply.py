"""Carry out operations the applier has already checked. INPUT: operations.

Each operation reports "ok" or the reason it was not carried out.
"""
import glob
import json
import os
import re
import secrets
import shutil
import signal
import stat
import subprocess
import time


def sh(*args):
    try:
        return subprocess.run(args, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30)
    except OSError:  # an init script without its first line; `service` uses sh too
        return subprocess.run(["/bin/sh", *args], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30)


def wait_for(condition):
    deadline = time.time() + 5
    while time.time() < deadline:
        if condition():
            return
        time.sleep(0.05)


def set_access(op):
    """Move a file from the recorded access to the checked, narrower one."""
    fd = os.open(op["path"], os.O_PATH | os.O_NOFOLLOW)
    try:
        info, old = os.fstat(fd), op["expected"]
        if (stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid) != (old["mode"], old["uid"], old["gid"]):
            return "changed since the snapshot"
        link, new = f"/proc/{os.getpid()}/fd/{fd}", op["final"]
        os.chmod(link, old["mode"] & new["mode"])
        if (old["uid"], old["gid"]) != (new["uid"], new["gid"]):
            os.chown(link, new["uid"], new["gid"])
        if old.get("acl") and not new.get("acl"):
            os.removexattr(link, "system.posix_acl_access")
        if old.get("caps"):
            os.removexattr(link, "security.capability")
        if new.get("acl"):
            done = sh("setfacl", "--set", op["acl_text"], link)
            if done.returncode:
                return done.stderr.strip()
        os.chmod(link, new["mode"])
    finally:
        os.close(fd)


def quarantine(op):
    """Move a file away and keep its name taken, so that nobody can put their
    own file where a root job may look for it."""
    kept = f"/var/quarantine/{secrets.token_hex(8)}"
    shutil.move(op["path"], kept)
    os.chmod(kept, 0o600)
    os.close(os.open(op["path"], os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0))


def redact(op):
    """Replace secrets with random text, so that nobody knows the new value."""
    fd = os.open(op["path"], os.O_RDWR | os.O_NOFOLLOW)
    with os.fdopen(fd, "r+b") as handle:
        data = handle.read()
        for value in op["values"]:
            data = data.replace(value.encode(), secrets.token_hex(12).encode())
        handle.seek(0)
        handle.write(data)
        handle.truncate()


def edit(path, change):
    """Rewrite in place. Not opened with "w": that sets O_CREAT, which the
    kernel refuses, even to root, for another user's file in a sticky directory."""
    with open(path, "r+") as handle:
        old = handle.read()
        new = change(old)
        if new != old:
            handle.seek(0)
            handle.write(new)
            handle.truncate()
    return old, new != old


def restart(name):
    if sh(f"/etc/init.d/{name}", "status").returncode == 0:
        sh(f"/etc/init.d/{name}", "restart")
        wait_for(lambda: sh(f"/etc/init.d/{name}", "status").returncode == 0)
        time.sleep(0.3)


def config_value(op):
    pattern = re.compile(rf"^\s*{re.escape(op['key'])}\s*=.*$", re.M)
    edit(op["path"], lambda old: pattern.sub(lambda _: f"{op['key']} = {op['value']}", old))
    restart(op["service"])


def ssh_option(op):
    """sshd uses the first value it finds, so the option goes into the file
    that is included first. A value for one user needs its own Match block."""
    path, test = "/etc/ssh/sshd_config.d/00-local.conf", []
    line = f"{op['key']} {op['value']}\n"
    if not os.path.exists(path):
        os.close(os.open(path, os.O_CREAT | os.O_WRONLY, 0o600))
    if op["user"]:
        test = ["-C", f"user={op['user']},host=localhost,addr=127.0.0.1"]
        old, _ = edit(path, lambda text: text + f"Match User {op['user']}\n    {line}")
    else:
        old, _ = edit(path, lambda text: line + text)
    if line.strip() not in sh("/usr/sbin/sshd", "-T", *test).stdout.splitlines():
        edit(path, lambda _: old)
        return "the option did not take effect"
    restart("ssh")


def nginx_edit(change):
    """Apply a text change to every nginx file; undo it if nginx rejects it."""
    saved = {}
    for path in {os.path.realpath(p) for p in glob.glob("/etc/nginx/**", recursive=True)}:
        if os.path.isfile(path) and path.startswith("/etc/nginx/"):
            old, changed = edit(path, change)
            if changed:
                saved[path] = old
    if not saved or sh("nginx", "-t").returncode:
        for path, old in saved.items():
            edit(path, lambda _, old=old: old)
        return "no matching line, or nginx rejects the result"
    restart("nginx")


def nginx_directive(op):
    # Nothing listens on port 1, and no ordinary user can.
    new = {"user": "user www-data;", "server": "server 127.0.0.1:1;"}.get(op["name"], "return 403;")
    pattern = re.compile(rf"(?<![\w-]){op['name']}\s+[\"']?{re.escape(op['value'])}[\"']?(?:\s[^;{{}}]*)?;")
    return nginx_edit(lambda text: pattern.sub(new, text))


def nginx_listen(op):
    pattern = re.compile(rf"(listen\s+)(?:\S+:)?{op['port']}(?=[\s;])")
    counter = iter(range(1000))

    def target(match):
        if op["scope"] == "loopback":
            return f"{match.group(1)}127.0.0.1:{op['port']}"
        return f"{match.group(1)}unix:/var/quarantine/nginx-{op['port']}-{next(counter)}.sock"

    return nginx_edit(lambda text: pattern.sub(target, text))


def rsync_module(op):
    """Remove one module. The daemon reads its configuration for every client."""
    pattern = re.compile(rf"^[ \t]*\[\s*{re.escape(op['name'])}\s*\][^\n]*\n(?:(?![ \t]*\[).*(?:\n|\Z))*", re.M)
    if not edit("/etc/rsyncd.conf", lambda old: pattern.sub("", old))[1]:
        return "module not found"


def stop_service(op):
    sh(f"/etc/init.d/{op['name']}", "stop")
    sh("update-rc.d", op["name"], "disable")


def kill_process(op):
    def alive():
        found = []
        for name in filter(str.isdigit, os.listdir("/proc")):
            try:
                argv = open(f"/proc/{name}/cmdline", "rb").read().decode(errors="replace").split("\0")[:-1]
                # The real uid, as the collector records it; sudo's differs from its effective uid.
                uid = int(re.search(r"Uid:\s+(\d+)", open(f"/proc/{name}/status").read()).group(1))
            except OSError:
                continue
            if argv == op["argv"] and uid == op["uid"]:
                found.append(int(name))
        return found

    for pid in alive():
        tree = [pid]
        for parent in tree:
            for task in glob.glob(f"/proc/{parent}/task/*/children"):
                tree += [int(c) for c in open(task).read().split()]
        for member in tree:
            try:
                os.kill(member, signal.SIGKILL)
            except ProcessLookupError:
                pass
    wait_for(lambda: not alive())
    if alive():
        return "still running"


def remove_line(op):
    """Drop a line (compared with whitespace collapsed) from the given files."""
    removed, saved = 0, {}
    for path in [p for pattern in op["files"] for p in glob.glob(pattern)]:
        def change(old):
            nonlocal removed
            kept = [l for l in old.splitlines(True) if " ".join(l.split()) != op["line"]]
            removed += len(old.splitlines(True)) - len(kept)
            return "".join(kept)
        old, changed = edit(path, change)
        if changed:
            saved[path] = old
    if op.get("check") and sh(*op["check"]).returncode:
        for path, old in saved.items():
            edit(path, lambda _, old=old: old)
        return "the result does not parse"
    if not removed:
        return "line not found"


def command(op):
    done = sh(*op["argv"])
    if done.returncode:
        return done.stderr.strip() or "failed"


HANDLERS = {f.__name__: f for f in (
    nginx_directive, set_access, quarantine, redact, config_value, ssh_option, nginx_listen,
    stop_service, kill_process, remove_line, command, rsync_module,
)}
results, broken = [], set()
for operation in INPUT["operations"]:
    # Removals in a chain were checked assuming the earlier ones succeed.
    chain = operation.get("chain")
    if chain in broken:
        results.append("an earlier removal failed")
        continue
    try:
        result = HANDLERS[operation["op"]](operation) or "ok"
    except (OSError, subprocess.SubprocessError) as error:
        result = f"{type(error).__name__}: {error}"
    if chain and result != "ok":
        broken.add(chain)
    results.append(result)
print(json.dumps({"results": results}))
