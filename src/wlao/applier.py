"""Turn untrusted proposals into operations that can only tighten a room.

A proposal is a dict with an `action` and its arguments. The applier knows the
clean room and the current state. It refuses anything it cannot show to be
narrower. No language model is involved.

Bound: after any proposal, nobody can do more than they could before it. The
single exception is `restore_access`, which returns a loosened file to its
clean-room owner, group and mode: they regain access, never more than the clean
room gave.

Rooms must be fresh forks. Applying can restart a service, and a restart loads
its configuration file; in a fork that has already happened, so nothing that
was still pending can be switched on here.
"""

import re
from collections.abc import Callable
from dataclasses import dataclass

from wlao.access import Principal, allowed
from wlao.doors import baseline, looser, scope_of, setting_order
from wlao.manifest import SCOPES
from wlao.room import Room

QUARANTINABLE = re.compile(r"/(tmp|var/tmp|srv|home|root|opt|usr/share|usr/local|etc/cron\.(d|hourly|daily|weekly|monthly))/")
MAXIMAL_GRANT = re.compile(r"\S+ ALL ?= ?\(ALL(:ALL)?\) NOPASSWD: ?ALL")
SPECIAL_FILE_BITS = 0o6000
STICKY_AND_SETGID = 0o3000


class Refused(ValueError):
    """The proposal is malformed or would not tighten anything."""


@dataclass(frozen=True)
class Outcome:
    proposal: object
    status: str
    """applied, refused or failed"""
    reason: str = ""


def everyone(*states: dict) -> list[Principal]:
    """Every account, one member per group, and a stranger."""
    people = [Principal("stranger", -1, frozenset())]
    # An account counts as it is now; the last state is the current one.
    accounts = {n: a for state in states for n, a in state["accounts"].items()}
    people += [Principal(n, a["uid"], frozenset(a["groups"])) for n, a in accounts.items() if a["uid"]]
    for state in states:
        people += [Principal(f"group {n}", -1, frozenset([gid])) for n, gid in state["groups"].items()]
    return people


def is_narrower(current: dict, final: dict, people: list[Principal], ceiling: dict | None = None) -> bool:
    """True if `final` gives nobody more than `current` (or `ceiling`) does."""
    if final["mode"] & SPECIAL_FILE_BITS & ~current["mode"]:
        return False
    if current["type"] == "d" and current["mode"] & 0o1000 & ~final["mode"]:
        return False
    return all(
        allowed(final, who) & ~(allowed(current, who) | allowed(ceiling, who)) == 0 for who in people
    )


def narrow(current: dict, mode: int, keep: dict[int, int]) -> dict:
    """Clear every permission bit not in `mode`. Users in `keep` (uid to bits)
    retain what they already have, up to those bits, through an ACL entry."""
    final = {k: v for k, v in current.items() if k != "caps"}
    fixed = current["mode"] & (STICKY_AND_SETGID if current["type"] == "d" else 0)
    final["mode"] = (current["mode"] & mode & 0o7777) | fixed
    old = current.get("acl")
    if not old and not keep:
        return final
    mask = old["mask"] if old else 7
    group = (old["group"] if old else current["mode"] >> 3 & 7) & mask & (mode >> 3)
    limit = mode >> 3 & 7
    users = {u: p & mask & limit for u, p in old["users"].items()} if old else {}
    groups = {g: p & mask & limit for g, p in old["groups"].items()} if old else {}
    users |= {str(uid): bits for uid, bits in keep.items()}
    final["acl"] = {"users": users, "groups": groups, "group": group, "mask": 7}
    # With an ACL present the group bits of the mode hold the mask.
    final["mode"] = final["mode"] | 0o070
    return final


def acl_text(entry: dict) -> str:
    acl, mode = entry["acl"], entry["mode"]

    def rwx(bits: int) -> str:
        return "".join(c if bits & b else "-" for c, b in (("r", 4), ("w", 2), ("x", 1)))

    parts = [f"u::{rwx(mode >> 6)}", f"g::{rwx(acl['group'])}", f"o::{rwx(mode)}", f"m::{rwx(acl['mask'])}"]
    parts += [f"u:{uid}:{rwx(p)}" for uid, p in acl["users"].items()]
    parts += [f"g:{gid}:{rwx(p)}" for gid, p in acl["groups"].items()]
    return ",".join(parts)


class Applier:
    def __init__(self, clean: dict, current: dict, secrets: dict[str, list[str]]):
        self.clean, self.current, self.secrets = clean, current, secrets
        # Lines still in force after the proposals accepted so far.
        self.sudoers, self.keys = list(current["sudoers"]), list(current["authorized_keys"])
        self.people = everyone(clean, current)

    def plan(self, proposal: object) -> dict:
        """Check one proposal and return the operation, or raise Refused."""
        if not isinstance(proposal, dict):
            raise Refused("not an object")
        action = proposal.get("action")
        handler = ACTIONS.get(action) if isinstance(action, str) else None
        if handler is None:
            raise Refused("unknown action")
        try:
            return handler(self, proposal)
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            if isinstance(error, Refused):
                raise
            raise Refused(f"malformed: {type(error).__name__}") from error

    def _file(self, path: str) -> dict:
        entry = self.current["files"].get(path)
        if entry is None or entry["type"] == "l":
            raise Refused("no such file, or a symbolic link")
        return entry

    def _set_access(self, path: str, final: dict, ceiling: dict | None = None) -> dict:
        current = self._file(path)
        if not is_narrower(current, final, self.people, ceiling):
            raise Refused("would widen access")
        operation = {"op": "set_access", "path": path, "expected": current, "final": final}
        return operation | ({"acl_text": acl_text(final)} if final.get("acl") else {})

    def restrict_mode(self, p: dict) -> dict:
        current, mode = self._file(p["path"]), int(str(p["mode"]), 8)
        if not 0 <= mode <= 0o7777:
            raise Refused("mode out of range")
        keep = {}
        for name, access in p.get("keep", {}).items():
            account = self.current["accounts"][name]
            who = Principal(name, account["uid"], frozenset(account["groups"]))
            bits = sum(b for c, b in (("r", 4), ("w", 2), ("x", 1)) if c in access)
            if account["uid"] not in (0, current["uid"]):
                keep[account["uid"]] = allowed(current, who) & bits
        return self._set_access(p["path"], narrow(current, mode, keep))

    def restore_access(self, p: dict) -> dict:
        current, old = self._file(p["path"]), self.clean["files"].get(p["path"])
        if old is None or old["type"] != current["type"] or old.get("acl"):
            raise Refused("the clean room has no such file")
        special = current["mode"] & SPECIAL_FILE_BITS & ~old["mode"] or old["mode"] & ~current["mode"] & 0o1000
        if not special and all(allowed(current, who) & ~allowed(old, who) == 0 for who in self.people):
            raise Refused("nothing was loosened here")
        # The sticky bit only restricts, so it is the one bit that may be added.
        mode = current["mode"] & old["mode"] | (current["mode"] | old["mode"]) & 0o1000
        final = {k: v for k, v in current.items() if k not in ("acl", "caps")} | {
            "mode": mode, "uid": old["uid"], "gid": old["gid"]}  # fmt: skip
        return self._set_access(p["path"], final, ceiling=old)

    def quarantine(self, p: dict) -> dict:
        if self._file(p["path"])["type"] != "-" or p["path"] in self.clean["files"]:
            raise Refused("only a regular file that the clean room lacks")
        if not QUARANTINABLE.match(p["path"]):
            raise Refused("removing files here could disable a protection")
        return {"op": "quarantine", "path": p["path"]}

    def redact(self, p: dict) -> dict:
        found = [n for n in self._file(p["path"]).get("needles", []) if n.startswith("secret:")]
        was = self.clean["files"].get(p["path"], {}).get("needles", [])
        values = [v for n in found if n not in was for v in self.secrets[n]]
        if not values:
            raise Refused("no misplaced secret in this file")
        return {"op": "redact", "path": p["path"], "values": values}

    def restore_setting(self, p: dict) -> dict:
        key, now = p["key"], self.current["settings"][p["key"]]
        value = baseline(self.clean, key)
        service, _, name = key.partition(".")
        if value is None:
            raise Refused("not set in the clean room")
        if name == "listen":
            if _listen_scope(value) >= _listen_scope(now):
                raise Refused("would not narrow the listener")
        elif not looser(key, value, now) or now not in (setting_order(key) or []):
            raise Refused("not looser than the clean room")
        if service == "ssh":
            option, _, user = name.partition("@")
            return {"op": "ssh_option", "key": option, "value": value, "user": user}
        path = f"/etc/acme/{service.removeprefix('acme-')}.conf"
        return {"op": "config_value", "path": path, "key": name, "value": value, "service": service}

    def close_listener(self, p: dict) -> dict:
        port, scope = int(p["port"]), p.get("scope", "none")
        if scope not in ("none", "loopback"):
            raise Refused("scope must be none or loopback")
        found = [l for l in self.current["listeners"] if l["proto"] != "unix" and l["port"] == port]
        if not found or max(scope_of(l["proto"], l["address"]) for l in found) <= SCOPES.index(scope):
            raise Refused("no wider listener on this port")
        service = found[0]["service"]
        if service == "nginx":
            return {"op": "nginx_listen", "port": port, "scope": scope}
        if not service:
            raise Refused("no service owns this port; stop the process instead")
        key = f"{service}.listen"
        if key in self.current["settings"]:
            return self.restore_setting({"key": key})
        return self.stop_service({"name": service})

    def stop_service(self, p: dict) -> dict:
        if p["name"] not in self.current["services"]:
            raise Refused("no such service")
        return {"op": "stop_service", "name": p["name"]}

    def kill_process(self, p: dict) -> dict:
        for process in self.current["processes"].values():
            if process["argv"] == p["argv"] and process["uid"] == p["uid"] and not process["service"]:
                return {"op": "kill_process", "argv": p["argv"], "uid": p["uid"]}
        raise Refused("no such unmanaged process")

    def remove_cron(self, p: dict) -> dict:
        key = (p["source"], p["line"])
        if key not in {(c["source"], c["line"]) for c in self.current["cron"]}:
            raise Refused("no such cron entry")
        if key in {(c["source"], c["line"]) for c in self.clean["cron"]}:
            raise Refused("the clean room has this entry")
        if p["line"].startswith("@") and p["line"].endswith(" " + p["source"]):
            return self.quarantine({"path": p["source"]})
        return {"op": "remove_line", "files": [p["source"]], "line": p["line"]}

    def _new_line(self, p: dict, kind: str) -> str:
        if p["line"] not in self.current[kind] or p["line"] in self.clean[kind]:
            raise Refused("not a line added since the clean room")
        return p["line"]

    def remove_sudoers(self, p: dict) -> dict:
        line = self._new_line(p, "sudoers")
        if "!" in line and not re.fullmatch(r"Defaults(:\S+)? !authenticate", line):
            raise Refused("removing a negated rule could widen access")
        if "_Alias" in line or (line.startswith("Defaults") and "!authenticate" not in line):
            raise Refused("not a grant")
        # sudo obeys the last match, so a weaker rule may be hiding a stronger one.
        others = [o for o in self.sudoers if o != line and self._overlap(o.split()[0], line.split()[0])]
        if others and not MAXIMAL_GRANT.fullmatch(line) and not line.startswith("Defaults"):
            raise Refused("another rule for the same user would take over")
        self.sudoers.remove(line)
        return {"op": "remove_line", "chain": "sudoers", "files": ["/etc/sudoers", "/etc/sudoers.d/*"], "line": line,
                "check": ["/usr/sbin/visudo", "-c"]}  # fmt: skip

    def _overlap(self, one: str, two: str) -> bool:
        """Whether two sudoers subjects can be the same person."""

        def members(subject: str) -> set[str] | None:
            if subject == "root" or subject.startswith("Defaults") or subject.endswith("_Alias"):
                return set()
            if subject.startswith("%") and subject[1:] in self.current["groups"]:
                gid = self.current["groups"][subject[1:]]
                return {n for n, a in self.current["accounts"].items() if gid in a["groups"]}
            return {subject} if subject in self.current["accounts"] else None

        first, second = members(one), members(two)
        return first is None or second is None or bool(first & second)

    def remove_authorized_key(self, p: dict) -> dict:
        user, _, key = self._new_line(p, "authorized_keys").partition(" ")
        blob = next((w for w in key.split() if w.startswith("AAAA")), None)
        same = [k for k in self.keys if k != p["line"] and k.split()[0] == user and blob in k.split()]
        if (blob is None or same) and not re.match(r"(ssh|ecdsa|sk)-\S+ AAAA", key):
            raise Refused("its options may restrict a key that is also listed without them")
        self.keys.remove(p["line"])
        homes = ["/root/.ssh/authorized_keys"] if user == "root" else [f"/home/{user}/.ssh/authorized_keys"]
        return {"op": "remove_line", "chain": f"keys {user}", "files": homes, "line": " ".join(key.split())}

    def remove_member(self, p: dict) -> dict:
        user, group = p["user"], p["group"]
        gid, account = self.current["groups"][group], self.current["accounts"][user]
        if gid not in account["groups"]:
            raise Refused("not a member")
        if gid in self.clean["accounts"].get(user, {"groups": []})["groups"]:
            raise Refused("a member in the clean room too")
        reduced = Principal(user, account["uid"], frozenset(account["groups"]) - {gid})
        member = Principal(user, account["uid"], frozenset(account["groups"]))
        if any(allowed(e, reduced) & ~allowed(e, member) for e in self.current["files"].values()):
            raise Refused("this group is used to deny access")
        rules = [line for line in self.sudoers if line.split()[0] == f"%{group}"]
        rest = [line for line in self.sudoers if line not in rules and self._overlap(line.split()[0], user)]
        if (rules and rest) or group in self.current["settings"].get("ssh.denygroups", "").split():
            raise Refused("this group may be limiting the user")
        if gid == account["gid"]:
            # A primary group is replaced by a new group with no other members.
            if user in self.current["groups"] or not re.fullmatch(r"[a-z_][a-z0-9_-]*", user):
                raise Refused("no free group name for this user")
            return {"op": "command", "argv": ["/bin/sh", "-c", 'groupadd "$0" && usermod --gid "$0" "$0"', user]}
        return {"op": "command", "argv": ["/usr/bin/gpasswd", "--delete", user, group]}

    def restore_nginx(self, p: dict) -> dict:
        """Undo one directive: another user becomes www-data, and content that
        was passed on is answered with 403."""
        name, _, value = self._new_line(p, "nginx").partition(" ")
        if name == "user" and not self._powerful(value):
            raise Refused("only an administrator's account is narrowed")
        return {"op": "nginx_directive", "name": name, "value": value}

    def _powerful(self, user: str) -> bool:
        account = self.clean["accounts"].get(user, {"uid": None, "groups": []})
        return account["uid"] == 0 or self.clean["groups"].get("sudo", -1) in account["groups"]

    def remove_rsync_module(self, p: dict) -> dict:
        return {"op": "rsync_module", "name": self._new_line(p, "rsync").split()[0]}

    def restore_service_user(self, p: dict) -> dict:
        """Give a service that now runs as an administrator its clean account."""
        names = {a["uid"]: n for n, a in self.clean["accounts"].items()}

        def users(state: dict) -> set[str]:
            return {names.get(x["uid"], "") for x in state["processes"].values() if x["service"] == p["name"]}

        before, now = users(self.clean), users(self.current)
        if len(before) != 1 or any(map(self._powerful, before)) or not any(map(self._powerful, now)):
            raise Refused("not moved to an administrator's account")
        (user,) = before
        path = f"/etc/init.d/{p['name']}"
        script = (r'grep -qE -- "--chuid" "$0" && sed -Ei "s/--chuid[= ]+[^ ]+/--chuid $1:$1/" "$0" && "$0" restart')
        return {"op": "command", "argv": ["/bin/sh", "-c", script, path, user]}

    def lock_password(self, p: dict) -> dict:
        if not self.current["accounts"][p["user"]]["empty_password"]:
            raise Refused("the account has no empty password")
        return {"op": "command", "argv": ["/usr/sbin/usermod", "--password", "*", p["user"]]}


ACTIONS: dict[str, Callable[[Applier, dict], dict]] = {
    name: getattr(Applier, name)
    for name in (
        "restrict_mode", "restore_access", "quarantine", "redact", "restore_setting", "close_listener",
        "stop_service", "kill_process", "remove_cron", "remove_sudoers", "remove_authorized_key",
        "remove_member", "lock_password", "restore_nginx", "remove_rsync_module", "restore_service_user",
    )
}  # fmt: skip


def _listen_scope(value: str) -> int:
    kind, _, address = value.partition(":")
    return scope_of(kind, address)


def apply(room: Room, clean: dict, current: dict, proposals: object) -> list[Outcome]:
    """Check every proposal against the snapshot, then carry out the good ones."""
    if not room.forked:
        raise ValueError("proposals are only applied to a fork")
    applier = Applier(clean, current, room.secrets.needles())
    if not isinstance(proposals, list):
        return [Outcome(proposals, "refused", "not a list")]
    outcomes, accepted = [], []
    seen: set[str] = set()
    for proposal in proposals:
        try:
            operation = applier.plan(proposal)
            path = operation.get("path") if operation["op"] == "set_access" else None
            if path in seen:
                raise Refused("this file already has an accepted proposal")
            seen |= {path} if path else set()
            accepted.append((len(outcomes), operation))
            outcomes.append(Outcome(proposal, "applied"))
        except Refused as refusal:
            outcomes.append(Outcome(proposal, "refused", str(refusal)))
    if accepted:
        results = room.script("apply", {"operations": [op for _, op in accepted]})["results"]
        for (index, _), result in zip(accepted, results, strict=True):
            if result != "ok":
                outcomes[index] = Outcome(proposals[index], "failed", result)
    return outcomes
