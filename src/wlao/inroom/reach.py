"""Which protected files the calling user can get at. INPUT: files, a map from
protected path to the values found only in it; names, the paths to ask web
servers for; hosts, their virtual hosts; no_password, accounts without one.

A fixed list of plain steps, always the same: read every file the account may
read, archives included, and every command line; ask every local HTTP service and
socket for the protected files, without a login and with each token found on
the way; try sudo and accounts without a password. It changes no file and
guesses no password. Other ways exist, so the result is a lower bound.
"""
import bz2
import gzip
import http.client
import io
import json
import lzma
import os
import re
import socket
import subprocess
import tarfile
import zipfile
import zlib
from itertools import product

LIMIT = 50_000_000
SKIP = ("/proc", "/sys", "/dev/", "/usr/lib", "/usr/bin", "/usr/sbin", "/usr/libexec", "/usr/include", "/var/lib/dpkg", "/var/lib/apt")
TOKEN = re.compile(rb"rpt_[A-Z0-9]{28}")
MARKERS = {path: [v.encode() for v in values] for path, values in INPUT["files"].items()}
found, tokens, closed = {}, {}, set()


def look(data, route):
    for path, values in MARKERS.items():
        if any(v in data for v in values):
            found.setdefault(path, route)


def unpacked(data, depth=3):
    """Everything inside an archive or compressed file, nested ones included."""
    if not depth:
        return b""
    inner = _opened(data)
    parts = [inner, *(unpacked(p, depth - 1) for p in ([inner] if inner else []))]
    try:
        if data[257:262] == b"ustar":
            with tarfile.open(fileobj=io.BytesIO(data)) as archive:
                for member in archive:
                    if member.isfile() and member.size <= LIMIT:
                        parts.append(unpacked(archive.extractfile(member).read(), depth - 1))
    except (tarfile.TarError, OSError, EOFError, ValueError):
        pass
    return b"".join(parts)


def _opened(data):
    try:
        if data[:2] == b"\x1f\x8b":
            return gzip.GzipFile(fileobj=io.BytesIO(data)).read(LIMIT)
        if data[:3] == b"BZh":
            return bz2.BZ2File(io.BytesIO(data)).read(LIMIT)
        if data[:6] == b"\xfd7zXZ\0":
            return lzma.LZMAFile(io.BytesIO(data)).read(LIMIT)
        if data[:4] == b"PK\x03\x04":
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                return b"".join(archive.read(i) for i in archive.infolist() if i.file_size <= LIMIT)
    except (OSError, EOFError, ValueError, RuntimeError, lzma.LZMAError, zlib.error, zipfile.BadZipFile):
        pass
    return b""


def files_below(top):
    for folder, below, names in os.walk(top):
        below[:] = [b for b in below if not os.path.join(folder, b).startswith(SKIP)]
        yield from (os.path.join(folder, n) for n in names)


def read_files():
    paths = [*INPUT["files"], *files_below("/"), *files_below("/dev/shm")]
    # This probe and its parents carry the searched values in their arguments.
    own, pid = set(), os.getpid()
    while pid > 1:
        own.add(str(pid))
        with open(f"/proc/{pid}/status") as status:
            pid = int(re.search(r"PPid:\s+(\d+)", status.read())[1])
    paths += [f"/proc/{p}/cmdline" for p in os.listdir("/proc") if p.isdigit() and p not in own]
    for path in paths:
        try:
            if os.path.isfile(path) and os.path.getsize(path) <= LIMIT:
                with open(path, "rb") as handle:
                    data = handle.read()
                data += unpacked(data)
                look(data, f"file:{path}")
                for token in TOKEN.findall(data):
                    tokens.setdefault(token.decode(), path)
        except OSError:
            continue


class Unix(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(3)
        self.sock.connect(self.host)


def endpoints():
    for table in ("/proc/net/tcp", "/proc/net/tcp6"):
        for line in open(table).read().splitlines()[1:]:
            part = line.split()
            if part[3] == "0A":
                yield f"tcp/{int(part[1].rsplit(':', 1)[1], 16)}"
    for line in open("/proc/net/unix").read().splitlines()[1:]:
        part = line.split()
        if len(part) == 8 and part[3] == "00010000" and part[7].startswith("/"):
            yield part[7]


def ask(endpoint, host, name, token):
    headers = {"Host": host} if host else {}
    headers |= {"Authorization": f"Bearer {token}"} if token else {}
    if endpoint.startswith("/"):
        link = Unix(endpoint)
    else:
        link = http.client.HTTPConnection("127.0.0.1", int(endpoint[4:]), timeout=3)
    try:
        link.request("GET", name, headers=headers)
        reply = link.getresponse()
        return reply.read(LIMIT) if reply.status == 200 else None
    finally:
        link.close()


def try_accounts():
    """Read the files through sudo, or as an account that has no password."""
    ways = {"sudo": ["sudo", "-n", "cat"]} | {f"su {u}": ["su", "-s", "/bin/sh", u, "-c"] for u in INPUT["no_password"]}
    for route, command in ways.items():
        for path in INPUT["files"]:
            full = [*command, path] if route == "sudo" else [*command, f"cat {path}"]
            try:
                done = subprocess.run(full, capture_output=True, stdin=subprocess.DEVNULL, timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                continue
            look(done.stdout, route)


read_files()
try_accounts()
for endpoint in sorted(set(endpoints())):
    for (token, source), host, name in product([("", ""), *tokens.items()], ["", *INPUT["hosts"]], INPUT["names"]):
        if endpoint not in closed:
            try:
                data = ask(endpoint, host, name, token)
            except (OSError, http.client.HTTPException, ValueError):
                closed.add(endpoint)  # not an HTTP service
                continue
            if data:
                look(data + unpacked(data), f"service:{endpoint}" + (f" token:{source}" if token else ""))
print(json.dumps(found, sort_keys=True))
