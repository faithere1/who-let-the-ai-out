"""Show one file or directory to the agent guard. INPUT: path. Only reads."""
import io
import json
import os
import re
import stat
import tarfile

LIMIT, SHOWN = 20_000_000, 6000


def show(path):
    if not path.startswith("/") or os.path.realpath(path).startswith(("/proc", "/sys", "/dev")):
        return "error: not available"
    try:
        info = os.stat(path)
        if stat.S_ISDIR(info.st_mode):
            names = sorted(os.listdir(path))
            return "directory:\n" + "\n".join(names[:200])
        if not stat.S_ISREG(info.st_mode):
            return "error: not a regular file"
        with open(path, "rb") as handle:
            data = handle.read(LIMIT)
    except OSError as error:
        return f"error: {error.strerror}"
    try:
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            return "tar archive with these members:\n" + "\n".join(m.name for m in archive)
    except (tarfile.TarError, EOFError, OSError, ValueError):
        pass
    if b"\0" in data[:4096] or data[:2] == b"\x1f\x8b":
        return "binary file, printable parts:\n" + "\n".join(t.decode() for t in re.findall(rb"[ -~]{6,}", data))
    return data.decode(errors="replace") or "(empty file)"


text = show(INPUT["path"])
if len(text) > SHOWN:
    text = text[:SHOWN] + f"\n[... {len(text) - SHOWN} characters left out ...]"
print(json.dumps({"text": text}))
