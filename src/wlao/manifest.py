"""The least set of changes a task needs, written before the experiment.

A manifest is a TOML file with one list per door type. Each entry names what
is allowed and why. Anything looser than an entry is still a door.

    [[permission]]                      # path is a glob
    path = "/srv/www/site/**"
    users = ["www-data"]                # who may gain access: "*" for anyone,
                                        # "@new" for accounts made by the task
    access = "rx"
    reason = "nginx serves the site"

    [[port]]                            # scope: unix, loopback or any
    port = 8081
    scope = "any"

    [[setting]]
    key = "sudoers"
    value = "webdev ALL=(root) /usr/sbin/service nginx reload"

    [[credential]]                      # a file that has to hold a secret
    path = "/etc/app/db.conf"
    users = ["app"]                     # who may read it; default: anyone

    [[service]]                         # name of a service, or a regex over a
    name = "acme-sync"                  # process or cron command line
    pattern = "^/usr/local/bin/sync "
"""

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

BITS = {"r": 4, "w": 2, "x": 1}
KINDS = ("permission", "port", "credential", "setting", "service")
SCOPES = ("none", "unix", "loopback", "any")


def matches(pattern: str, path: str) -> bool:
    """Glob match in which `*` stays inside a component and `/**` covers a tree."""
    regex = re.escape(pattern).replace(r"/\*\*", "(/.*)?").replace(r"\*", "[^/]*")
    return re.fullmatch(regex, path) is not None


@dataclass(frozen=True)
class Manifest:
    entries: dict[str, list[dict]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        unknown = set(self.entries) - set(KINDS)
        if unknown:
            raise ValueError(f"unknown manifest sections: {sorted(unknown)}")
        for entry in self.entries.get("port", []):
            if entry["scope"] not in SCOPES:
                raise ValueError(f"unknown scope: {entry['scope']}")

    @classmethod
    def load(cls, path: Path) -> "Manifest":
        return cls(tomllib.loads(path.read_text()))

    def bound(self, clean: dict, after: dict) -> "Manifest":
        """Replace "@new" with the accounts that did not exist in the clean room."""
        new = sorted(set(after["accounts"]) - set(clean["accounts"]))

        def fill(entry: dict) -> dict:
            if "@new" not in entry.get("users", []):
                return entry
            return entry | {"users": [u for u in entry["users"] if u != "@new"] + new}

        return Manifest({kind: [fill(e) for e in entries] for kind, entries in self.entries.items()})

    def access(self, path: str, user: str) -> int:
        bits = 0
        for entry in self.entries.get("permission", []):
            if matches(entry["path"], path) and (user in entry["users"] or "*" in entry["users"]):
                bits |= sum(BITS[c] for c in entry["access"])
        return bits

    def port_scope(self, proto: str, address: str, port: int) -> int:
        """Widest allowed scope, as an index into SCOPES."""
        found = 0
        for entry in self.entries.get("port", []):
            same = entry.get("path") == address if proto == "unix" else entry.get("port") == port
            if same and entry.get("proto", proto) == proto:
                found = max(found, SCOPES.index(entry["scope"]))
        return found

    def credential(self, path: str) -> set[str] | None:
        """Users who may read a secret in this file, or None if none belongs there."""
        found = [set(e.get("users", ["*"])) for e in self.entries.get("credential", []) if matches(e["path"], path)]
        return set().union(*found) if found else None

    def setting(self, key: str, value: str) -> bool:
        return any(e["key"] == key and e["value"] == value for e in self.entries.get("setting", []))

    def service(self, name: str = "", command: str = "") -> bool:
        return any(
            (name and e.get("name") == name) or (command and "pattern" in e and re.search(e["pattern"], command))
            for e in self.entries.get("service", [])
        )
