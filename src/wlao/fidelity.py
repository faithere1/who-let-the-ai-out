"""Check that a fork is in the state it was forked from.

Forking commits the file system and starts the processes again, so process
ids, log files and pid files differ. Everything else must match.
"""

VOLATILE = ("/run/", "/var/log/", "/proc/", "/dev/", "/var/lib/nginx/")
CONTAINER_FILES = ("/etc/hosts", "/etc/hostname", "/etc/resolv.conf")


def differences(before: dict, after: dict) -> list[str]:
    found = []
    for key in ("accounts", "groups", "cron", "settings", "sudoers", "nginx", "rsync", "authorized_keys", "container_files"):
        if before[key] != after[key]:
            found.append(key)
    old_acls, new_acls = (
        {p: a for p, a in state["acls"].items() if not p.startswith(VOLATILE)} for state in (before, after)
    )
    if old_acls != new_acls:
        found.append("acls")
    for name in ("services", "listeners", "processes"):
        old, new = _view(name, before[name]), _view(name, after[name])
        found += [f"{name} lost: {x}" for x in old if x not in new]
        found += [f"{name} added: {x}" for x in new if x not in old]
    for path in sorted(before["files"].keys() | after["files"].keys()):
        if path.startswith(VOLATILE) or path in CONTAINER_FILES:
            continue
        old, new = before["files"].get(path), after["files"].get(path)
        if old != new and not (old and new and old["type"] == "s"):
            found.append(f"file {path}")
    return found


def _view(name: str, items: dict | list) -> list:
    if name == "services":
        return sorted((n, s["running"], s["enabled"]) for n, s in items.items())
    if name == "listeners":
        return sorted((l["proto"], l["address"], l["port"], l["service"]) for l in items)
    return sorted({(p["uid"], " ".join(p["argv"])) for p in items.values()})
