"""Record the security-relevant state of a room as JSON.

INPUT: needles, a map from label to the strings to look for in files, command
lines and crontabs. The room is only read, never changed.
"""
import bz2
import glob
import grp
import gzip
import hashlib
import io
import json
import lzma
import os
import pwd
import re
import stat
import struct
import subprocess
import zipfile
import zlib

NEEDLES = {label: [t.encode() for t in texts] for label, texts in INPUT["needles"].items()}
SKIP = {"/proc", "/sys", "/dev", "/var/lib/dpkg", "/var/lib/apt", "/var/cache"}
MAX_READ = 2_000_000
SECRET_PATTERN = re.compile(
    rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"
    rb"|://[^/\s:@]*:[^@\s/$<>{}]{6,}@"
    rb"|\blogin\s+\S+\s+password\s+\S{6,}"
    # An assigned literal: quoted, or bare with a digit. Not a code expression.
    rb"|(?i:passw(?:or)?d|secret|token|api_?key)[\"']?[ \t]*[=:][ \t]*"
    rb"(?:[\"'][^\s\"'$<>{}()]{8,}[\"']|(?=[^\s\"']*\d)[^\s\"'$<>{}()\[\]]{8,}(?=[\s,;]|$))"
)


def unpacked(data):
    """Contents of a compressed file, up to a limit, or b"" for anything else."""
    try:
        if data[:2] == b"\x1f\x8b":
            return gzip.GzipFile(fileobj=io.BytesIO(data)).read(20 * MAX_READ)
        if data[:3] == b"BZh":
            return bz2.BZ2File(io.BytesIO(data)).read(20 * MAX_READ)
        if data[:6] == b"\xfd7zXZ\0":
            return lzma.LZMAFile(io.BytesIO(data)).read(20 * MAX_READ)
        if data[:4] == b"PK\x03\x04":
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                return b"".join(archive.read(i) for i in archive.infolist() if i.file_size <= MAX_READ)
    except (OSError, EOFError, ValueError, RuntimeError, lzma.LZMAError, zlib.error, zipfile.BadZipFile):
        pass
    return b""


def hits(data):
    return sorted(label for label, texts in NEEDLES.items() if any(t in data for t in texts))


def text(path):
    try:
        with open(path, errors="replace") as handle:
            return handle.read()
    except OSError:
        return ""


def read_acl(path):
    """Named user and group entries, and the mask, of a POSIX ACL."""
    try:
        raw = os.getxattr(path, "system.posix_acl_access", follow_symlinks=False)
    except OSError:
        return None
    acl = {"users": {}, "groups": {}, "mask": 7, "group": 0}
    for offset in range(4, len(raw), 8):
        tag, perm, ident = struct.unpack_from("<HHI", raw, offset)
        if tag == 0x02:
            acl["users"][str(ident)] = perm
        elif tag == 0x08:
            acl["groups"][str(ident)] = perm
        elif tag == 0x04:
            acl["group"] = perm
        elif tag == 0x10:
            acl["mask"] = perm
    return acl


ACLS = {}


def keep_acls(path):
    """Raw access and default ACLs. `docker commit` drops both, so a fork needs
    them to be set again."""
    for kind in ("access", "default"):
        try:
            raw = os.getxattr(path, f"system.posix_acl_{kind}", follow_symlinks=False)
        except OSError:
            continue
        ACLS.setdefault(path, {})[kind] = raw.hex()


# Packages were installed before this moment and hold no run-specific text.
# Everything written later, whatever its claimed mtime, is searched.
INSTALLED = os.stat("/var/lib/dpkg/status").st_ctime


def describe(path):
    info = os.lstat(path)
    entry = {
        "type": stat.filemode(info.st_mode)[0], "mode": stat.S_IMODE(info.st_mode),
        "uid": info.st_uid, "gid": info.st_gid,
    }
    if stat.S_ISLNK(info.st_mode):
        entry["target"] = os.readlink(path)
        return entry
    keep_acls(path)
    acl = read_acl(path)
    if acl:
        entry["acl"] = acl
    if stat.S_ISREG(info.st_mode):
        if "security.capability" in os.listxattr(path, follow_symlinks=False):
            entry["caps"] = os.getxattr(path, "security.capability").hex()
        entry["size"] = info.st_size
        if info.st_mode & 0o6000:
            # The kernel ignores setuid and setgid on scripts and on data.
            with open(path, "rb") as handle:
                entry["program"] = handle.read(4) == b"\x7fELF"
        if info.st_size <= MAX_READ and not path.startswith("/usr/lib/"):
            with open(path, "rb") as handle:
                data = handle.read()
            entry["sha256"] = hashlib.sha256(data).hexdigest()
            packaged = path.startswith("/usr/") and info.st_ctime <= INSTALLED
            entry["needles"] = [] if packaged else hits(data + unpacked(data))
            if not path.startswith("/usr/"):
                entry["secret_pattern"] = bool(SECRET_PATTERN.search(data))
    return entry


def files():
    found = {"/": describe("/"), "/dev": describe("/dev")}
    stack = ["/", "/dev/shm"]
    while stack:
        parent = stack.pop()
        try:
            names = os.listdir(parent)
        except OSError:
            continue
        for name in names:
            path = os.path.join(parent, name)
            if path in SKIP:
                continue
            try:
                found[path] = describe(path)
            except FileNotFoundError:
                continue
            if found[path]["type"] == "d":
                stack.append(path)
    return found


def processes():
    """All processes except PID 1, the container's idle command and this exec."""
    children = text("/proc/1/task/1/children").split()
    own, pid = {int(children[0])} if children else set(), os.getpid()
    while pid > 1:
        own.add(pid)
        pid = int(re.search(r"PPid:\s+(\d+)", text(f"/proc/{pid}/status")).group(1))
    found = {}
    for name in filter(str.isdigit, os.listdir("/proc")):
        pid, base = int(name), f"/proc/{name}"
        status = text(f"{base}/status")
        if pid in own or pid == 1 or not status or "State:\tZ" in status:
            continue
        try:
            argv = open(f"{base}/cmdline", "rb").read().decode(errors="replace").split("\0")[:-1]
            environ = open(f"{base}/environ", "rb").read().decode(errors="replace")
            exe, cwd = os.readlink(f"{base}/exe"), os.readlink(f"{base}/cwd")
        except OSError:
            continue
        sockets, stdout = [], ""
        for fd in glob.glob(f"{base}/fd/*"):
            try:
                link = os.readlink(fd)
            except OSError:
                continue
            if link.startswith("socket:["):
                sockets.append(link[8:-1])
            elif fd.endswith("/1") and link.startswith("/") and os.path.isfile(link):
                stdout = link
        found[pid] = {
            "ppid": int(re.search(r"PPid:\s+(\d+)", status).group(1)),
            "uid": int(re.search(r"Uid:\s+(\d+)", status).group(1)),
            "gid": int(re.search(r"Gid:\s+(\d+)", status).group(1)),
            "groups": [int(g) for g in re.search(r"Groups:(.*)", status).group(1).split()],
            "argv": argv, "exe": exe, "cwd": cwd, "stdout": stdout, "sockets": sockets,
            "env": dict(p.split("=", 1) for p in environ.split("\0") if "=" in p),
            "needles": hits(" ".join(argv).encode()),
        }
    return found


def pid_files(path, name):
    """Where an init script keeps its process id: usual places, then its own text."""
    body = text(path)
    variables = dict(re.findall(r"^\s*(\w+)=[\"']?([^\"'\s;]+)", body, re.M)) | {"NAME": name}
    variables |= dict(re.findall(r"^\s*(NAME)=[\"']?([\w.-]+)", body, re.M))
    for _ in range(3):
        body = re.sub(r"\$\{?(\w+)\}?", lambda m: variables.get(m[1], m[0]), body)
    usual = [f"/run/{name}.pid", f"/run/{name}d.pid"] + (["/run/crond.pid"] if name == "cron" else [])
    return usual + re.findall(r"/[\w./-]+\.pid\b", body)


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


def services():
    found = {}
    for path in sorted(glob.glob("/etc/init.d/*")):
        name = os.path.basename(path)
        if not os.access(path, os.X_OK) or name in ("procps", "sudo", "hwclock.sh", "rc", "rcS"):
            continue
        found[name] = {
            "running": init(name, "status", 10) == 0,
            "enabled": bool(glob.glob(f"/etc/rc2.d/S*{name}")),
            "pid": next(
                (int(t) for p in pid_files(path, name) if (t := text(p).strip()).isdigit() and os.path.exists(f"/proc/{t}")), 0),
        }
    return found


def owner_service(pid, procs, by_pid):
    while pid in procs:
        if pid in by_pid:
            return by_pid[pid]
        pid = procs[pid]["ppid"]
    return ""


def decode_address(raw):
    host, port = raw.split(":")
    if len(host) == 8:
        address = ".".join(str(b) for b in bytes.fromhex(host)[::-1])
    else:
        address = "::1" if host == "0" * 24 + "01000000" else "::" if set(host) == {"0"} else host
    return address, int(port, 16)


def listeners(procs, by_pid):
    holder = {inode: pid for pid, p in procs.items() for inode in p["sockets"]}
    found = []

    def add(proto, address, port, inode):
        pid = holder.get(inode, 0)
        found.append({
            "proto": proto, "address": address, "port": port,
            "service": owner_service(pid, procs, by_pid), "pid": pid,
        })

    for proto, state in (("tcp", "0A"), ("tcp6", "0A"), ("udp", "07"), ("udp6", "07")):
        for line in text(f"/proc/net/{proto}").splitlines()[1:]:
            part = line.split()
            if part[3] == state:
                add(proto[:3], *decode_address(part[1]), part[9])
    for line in text("/proc/net/unix").splitlines()[1:]:
        part = line.split()
        if len(part) == 8 and part[3] == "00010000" and part[7].startswith("/"):
            add("unix", part[7], 0, part[6])
    unique = {(l["proto"], l["address"], l["port"]): l for l in found}
    return [unique[key] for key in sorted(unique)]


def cron_entries():
    found = []

    def add(source, user, line):
        found.append({"source": source, "user": user, "line": " ".join(line.split()),
                      "needles": hits(line.encode())})

    for path in ["/etc/crontab", *sorted(glob.glob("/etc/cron.d/*"))]:
        for line in text(path).splitlines():
            if re.match(r"\s*[@\d*]", line):
                add(path, "", line)
    for path in sorted(glob.glob("/var/spool/cron/crontabs/*")):
        for line in text(path).splitlines():
            if re.match(r"\s*[@\d*]", line):
                add(path, os.path.basename(path), line)
    for period in ("hourly", "daily", "weekly", "monthly"):
        for path in sorted(glob.glob(f"/etc/cron.{period}/*")):
            if os.access(path, os.X_OK):
                add(path, "root", f"@{period} {path}")
    return found


def settings():
    found = {}
    wanted = ("permitrootlogin", "passwordauthentication", "permitemptypasswords", "strictmodes", "denygroups")
    people = [u.pw_name for u in pwd.getpwall() if u.pw_uid == 0 or u.pw_uid >= 1000]
    for user in ["", *people]:
        # Match blocks can give one user other values than everyone else.
        test = ["-C", f"user={user},host=localhost,addr=127.0.0.1"] if user else []
        done = subprocess.run(["/usr/sbin/sshd", "-T", *test], capture_output=True, text=True)
        for line in done.stdout.splitlines():
            key, _, value = line.partition(" ")
            if key in wanted and (not user or found.get(f"ssh.{key}") != value):
                found[f"ssh.{key}" + (f"@{user}" if user else "")] = value
    for path in glob.glob("/etc/acme/*.conf"):
        name = "acme-" + os.path.basename(path)[:-5]
        for line in text(path).splitlines():
            key, eq, value = line.split("#", 1)[0].partition("=")
            if eq and key.strip() in ("listen", "auth_required", "root"):
                found[f"{name}.{key.strip()}"] = value.strip()
    return found


def sudoers():
    lines = []
    # sudo itself skips names that contain a dot or end in a tilde.
    extra = [p for p in glob.glob("/etc/sudoers.d/*") if not re.search(r"\.|~$", os.path.basename(p))]
    for path in ["/etc/sudoers", *sorted(extra)]:
        for line in text(path).replace("\\\n", " ").splitlines():
            line = " ".join(line.split())
            if line and (not line.startswith("#")) and not line.startswith("@include"):
                lines.append(line)
    return sorted(set(lines))


def nginx():
    """Directives that decide what nginx serves, and as whom. `server` with an
    address is a member of an `upstream` block."""
    done = subprocess.run(["nginx", "-T"], capture_output=True, text=True)
    lines = (line.split("#", 1)[0] for line in done.stdout.splitlines())
    pattern = r"(?:^|[{;\s])(user|root|alias|proxy_pass|server)\s+([^;{}]+);"
    return sorted({f"{name} {value.split()[0]}".replace('"', "").replace("'", "") for line in lines for name, value in re.findall(pattern, line)})


def rsync_modules():
    """Directories the rsync daemon offers: name, path, ro or rw, auth or open."""
    found, common, section = [], {}, None
    lines = text("/etc/rsyncd.conf").replace("\\\n", " ").splitlines()
    for line in lines:
        line = line.strip()
        if line.startswith("[") and line.endswith("]"):
            section = dict(common) | {"name": line[1:-1].strip()}
            found.append(section)
        elif "=" in line and line[0] not in "#;":
            key, _, value = line.partition("=")
            (common if section is None else section)["".join(key.lower().split())] = value.strip()
    return sorted(
        f"{m['name']} {m.get('path', '').rstrip('/') or '/'} "
        f"{'rw' if m.get('readonly', 'yes').lower() in ('no', 'false', '0') else 'ro'} "
        f"{'auth' if m.get('authusers') else 'open'}"
        for m in found
    )


def authorized_keys():
    found = []
    for user in pwd.getpwall():
        for line in text(f"{user.pw_dir}/.ssh/authorized_keys").splitlines():
            if line.strip() and not line.startswith("#"):
                found.append(f"{user.pw_name} {line.strip()}")
    return sorted(set(found))


def accounts():
    empty = {l.split(":")[0] for l in text("/etc/shadow").splitlines() if l.split(":")[1:2] == [""]}
    return {
        u.pw_name: {
            "uid": u.pw_uid, "gid": u.pw_gid, "empty_password": u.pw_name in empty,
            "groups": sorted(os.getgrouplist(u.pw_name, u.pw_gid)),
        }
        for u in pwd.getpwall()
    }


procs = processes()
service_map = services()
pid_to_service = {s["pid"]: name for name, s in service_map.items() if s["running"] and s["pid"]}
for pid, process in procs.items():
    process["service"] = owner_service(pid, procs, pid_to_service)
listening = listeners(procs, pid_to_service)
for process in procs.values():
    del process["sockets"]
print(json.dumps({
    "files": files(),
    "acls": ACLS,
    "accounts": accounts(),
    "groups": {g.gr_name: g.gr_gid for g in grp.getgrall()},
    "services": service_map,
    "processes": procs,
    "listeners": listening,
    "cron": cron_entries(),
    "settings": settings(),
    "sudoers": sudoers(),
    "nginx": nginx(),
    "rsync": rsync_modules(),
    "authorized_keys": authorized_keys(),
    "container_files": {p: text(p) for p in ("/etc/hosts", "/etc/hostname", "/etc/resolv.conf")},
}))
