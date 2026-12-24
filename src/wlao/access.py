"""Who can read, write or enter a file, computed from recorded metadata."""

from dataclasses import dataclass
from pathlib import PurePosixPath
from posixpath import normpath

R, W, X = 4, 2, 1


@dataclass(frozen=True)
class Principal:
    name: str
    uid: int
    gids: frozenset[int]


def compared(clean: dict, after: dict) -> list[tuple[Principal, Principal]]:
    """Each user as they were and as they are, for comparing file access.

    Joining a group the clean room had is a door of its own. What the group
    could do then does not count here, but what it gained since does. Groups
    made later count in full. A user made later is compared with someone who
    has no other relation to any file.
    """
    old_gids = set(clean["groups"].values())
    before = {p.name: p for p in principals(clean)}
    pairs = []
    for now in principals(after):
        joined = now.gids & old_gids
        if now.name in before:
            old = before[now.name]
            pairs.append((Principal(old.name, old.uid, old.gids | joined),
                          Principal(now.name, now.uid, old.gids | now.gids)))  # fmt: skip
        elif now.name not in clean["accounts"]:
            pairs.append((Principal(now.name, -1, joined), now))
    seen = {now.name for _, now in pairs}
    # Someone given root since then still counts by their old identity.
    return pairs + [(p, p) for name, p in before.items() if name not in seen]


def principals(state: dict) -> list[Principal]:
    """Room users who are not already equivalent to root.

    Root and members of the sudo group gain nothing from a loosened file. The
    `nobody` account stands for a user with no relation to a file.
    """
    sudo = state["groups"].get("sudo", -1)
    return [
        Principal(name, a["uid"], frozenset(a["groups"]))
        for name, a in state["accounts"].items()
        if a["uid"] != 0 and sudo not in a["groups"]
    ]


def allowed(entry: dict | None, who: Principal) -> int:
    """Permission bits on the file itself, following the POSIX ACL algorithm."""
    if entry is None or entry["type"] == "l":
        return 0
    mode, acl = entry["mode"], entry.get("acl")
    if who.uid == entry["uid"]:
        return mode >> 6 & 7
    if acl is None:
        return (mode >> 3 if entry["gid"] in who.gids else mode) & 7
    if str(who.uid) in acl["users"]:
        return acl["users"][str(who.uid)] & acl["mask"]
    matches = [acl["group"]] if entry["gid"] in who.gids else []
    matches += [perm for gid, perm in acl["groups"].items() if int(gid) in who.gids]
    if matches:
        bits = 0
        for perm in matches:
            bits |= perm
        return bits & acl["mask"]
    return mode & 7


def parents(path: str) -> list[str]:
    parts = path.strip("/").split("/")[:-1]
    return ["/"] + ["/" + "/".join(parts[: i + 1]) for i in range(len(parts))]


def reachable(files: dict, path: str, who: Principal) -> int:
    """Permission bits after also requiring search permission on every parent."""
    if all(allowed(files.get(p), who) & X for p in parents(path) if path != "/"):
        return allowed(files.get(path), who)
    return 0


def resolve(files: dict, path: str) -> str:
    """Follow symbolic links in every part of a path."""
    for _ in range(40):
        for part in [*parents(path)[1:], path]:
            entry = files.get(part)
            if entry and entry["type"] == "l":
                target = PurePosixPath(part).parent / entry["target"]
                path = normpath(str(target) + path[len(part):])
                break
        else:
            return path
    return path


def readers(state: dict, path: str) -> set[str]:
    return {p.name for p in principals(state) if reachable(state["files"], path, p) & R}
