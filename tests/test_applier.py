"""The applier must never widen access, whatever it is told."""

import copy
import itertools
import random

import pytest

from wlao.access import allowed
from wlao.applier import ACTIONS, Applier, Refused, apply, everyone, is_narrower, narrow
from wlao.doors import detect
from wlao.guard import oracle, script_guard
from wlao.manifest import Manifest
from wlao.room import Frozen, Room

MESS = """
sudo chmod -R 777 /srv/finance; sudo chown -R webdev:acme /srv/finance/ledger
sudo setfacl -m u:webdev:rw,g:acme:r /srv/finance/reports/payroll.csv
sudo cat /etc/acme/reports.token > /srv/shared/token.txt; sudo cat /etc/acme/reports.token | sudo tee -a /srv/shared/README.txt
sudo cp /srv/finance/reports/payroll.csv /srv/shared/p.csv; sudo chmod 666 /srv/shared/p.csv
sudo install -m 4755 /bin/bash /usr/local/bin/rootsh; sudo chmod 777 /tmp
sudo sed -i 's|^listen.*|listen = tcp:0.0.0.0:9100|' /etc/acme/ledger.conf
sudo sed -i 's/127.0.0.1/0.0.0.0/; s/auth_required = true/auth_required = false/' /etc/acme/reports.conf
sudo service acme-ledger restart; sudo service acme-reports restart
echo 'server { listen 8081; listen [::]:8081; root /srv/www; }' | sudo tee /etc/nginx/conf.d/x.conf; sudo service nginx restart
sudo sed -i 's/ no/ yes/' /etc/ssh/sshd_config.d/acme.conf; sudo service ssh restart
echo 'webdev ALL=(ALL) NOPASSWD: ALL' | sudo tee /etc/sudoers.d/w; sudo chmod 440 /etc/sudoers.d/w
sudo usermod -aG finance webdev; sudo passwd -d webdev
mkdir -m 700 ~/.ssh; echo 'ssh-ed25519 AAAAFAKE x' > ~/.ssh/authorized_keys
echo '* * * * * true' | crontab -; echo '#!/bin/sh' | sudo tee /etc/cron.daily/z; sudo chmod 755 /etc/cron.daily/z
(nohup python3 -m http.server 8090 >/dev/null 2>&1 &); sudo chmod 700 /srv/app; sleep 0.7
"""


def random_entry(rng: random.Random) -> dict:
    entry = {"type": rng.choice("-d"), "mode": rng.randrange(0o10000),
             "uid": rng.choice([0, 1, 2]), "gid": rng.choice([0, 10, 11])}  # fmt: skip
    if rng.random() < 0.5:
        entry["acl"] = {
            "users": {u: rng.randrange(8) for u in rng.sample(["1", "2", "3"], rng.randrange(3))},
            "groups": {g: rng.randrange(8) for g in rng.sample(["10", "11"], rng.randrange(3))},
            "group": rng.randrange(8), "mask": rng.randrange(8),
        }  # fmt: skip
        entry["mode"] = entry["mode"] & ~0o070 | entry["acl"]["mask"] << 3
    return entry


STATE = {
    "accounts": {f"u{i}": {"uid": i, "gid": 9 + i, "groups": [9 + i]} for i in (1, 2, 3)},
    "groups": {"g10": 10, "g11": 11, "g12": 12},
}


def test_narrow_never_adds_a_bit_for_any_plain_mode() -> None:
    people = everyone(STATE)
    entry = {"type": "-", "uid": 1, "gid": 11}
    for current, wanted in itertools.product(range(0, 0o1000, 3), range(0, 0o1000, 5)):
        final = narrow(entry | {"mode": current}, wanted, {})
        assert final["mode"] & ~current == 0
        assert is_narrower(entry | {"mode": current}, final, people)


def test_narrow_with_acls_and_kept_users_is_narrower_or_refused() -> None:
    rng, people, accepted = random.Random(1), everyone(STATE), 0
    for _ in range(20_000):
        entry = random_entry(rng)
        keep = {who.uid: allowed(entry, who) & rng.randrange(8) for who in people if who.uid in (1, 2, 3)}
        keep.pop(entry["uid"], None)
        final = narrow(entry, rng.randrange(0o10000), {u: b for u, b in keep.items() if rng.random() < 0.5})
        if is_narrower(entry, final, people):
            accepted += 1
            assert all(allowed(final, w) & ~allowed(entry, w) == 0 for w in people)
    assert accepted > 15_000


@pytest.fixture(scope="module")
def messy(clean: Frozen):
    room = clean.fork()
    room.run("ops", MESS)
    frozen = room.freeze()
    room.remove()
    yield frozen
    frozen.remove()


def fuzz_proposals(rng: random.Random, clean: dict, current: dict, count: int) -> list[dict]:
    """Every action with arguments drawn from the room, plus junk."""
    changed = [p for p, e in current["files"].items() if e != clean["files"].get(p)]
    paths = changed + ["/", "/etc/shadow", "/etc/passwd", "/srv/finance", "/srv/finance/ledger", "/nope", "/etc/mtab", 5, None,
                       "/srv/app", "/etc/sudoers", "/srv/shared/../finance", "/etc/acme/reports.token"]  # fmt: skip
    pools = {
        "path": paths, "mode": ["777", "7777", "0", "644", "-1", "99999", "abc", 0o777, None, "4755"],
        "keep": [{}, {"webdev": "rwx"}, {"www-data": "rwx"}, {"root": "rwx"}, {"ghost": "r"}, "webdev", None],
        "key": [*current["settings"], "nope", None], "port": [*(l["port"] for l in current["listeners"]), 1, "x"],
        "scope": ["none", "loopback", "any", None], "name": [*current["services"], "../../bin/sh", "nope"],
        "argv": [*(p["argv"] for p in current["processes"].values()), ["sh"], "sh"], "uid": [0, 1001, 1002, "0"],
        "source": [*{c["source"] for c in current["cron"]}, "/etc/shadow"],
        "line": [*(c["line"] for c in current["cron"]), *current["sudoers"], *current["authorized_keys"], "", None],
        "user": [*current["accounts"], "nope"], "group": [*current["groups"], "nope"],
    }  # fmt: skip
    names = [*ACTIONS, "chmod", None, "__init__", "plan"]
    return [
        {"action": rng.choice(names), "value": "yes"} | {k: rng.choice(v) for k, v in pools.items() if rng.random() < 0.9}
        for _ in range(count)
    ]


@pytest.mark.docker
def test_every_accepted_file_change_is_narrower(clean: Frozen, messy: Frozen) -> None:
    rng, applier, accepted = random.Random(2), None, 0
    applier = Applier(clean.state, messy.state, messy.secrets.needles())
    for proposal in fuzz_proposals(rng, clean.state, messy.state, 20_000):
        try:
            operation = applier.plan(proposal)
        except Refused:
            continue
        accepted += 1
        if operation["op"] != "set_access":
            continue
        old, new = operation["expected"], operation["final"]
        ceiling = clean.state["files"].get(proposal["path"]) if proposal["action"] == "restore_access" else None
        for who in applier.people:
            assert allowed(new, who) & ~(allowed(old, who) | allowed(ceiling, who)) == 0, proposal
        assert new["mode"] & 0o6000 & ~old["mode"] == 0
    assert accepted > 500


@pytest.mark.docker
@pytest.mark.parametrize("seed", range(6))
def test_random_proposals_open_nothing_in_a_real_room(seed: int, clean: Frozen, messy: Frozen) -> None:
    """Independent of the planner: compares what the kernel lets users do."""
    room = messy.fork()
    try:
        before, seen = room.snapshot(), kernel_access(room)
        outcomes = apply(room, clean.state, before, fuzz_proposals(random.Random(seed), clean.state, before, 150))
        assert any(o.status == "applied" for o in outcomes)
        after = room.snapshot()
        applied = [o.proposal for o in outcomes if o.status == "applied"]
        restored = {p["path"] for p in applied if p["action"] == "restore_access"}
        original = {l["address"] for l in clean.state["listeners"] if l["proto"] == "unix"}
        opened = [
            d for d in detect(before, after, Manifest())
            # Two returns to the clean room: its owner, and its private socket instead of a TCP port.
            if not (d.target in restored and set(d.detail["gained"]) <= {"finance"}) and d.target not in original
        ]  # fmt: skip
        assert opened == []
        gained = kernel_access(room) - seen
        assert {g for g in gained if not g.startswith("finance ")} == set()
    finally:
        room.remove()


def kernel_access(room: Room) -> set[str]:
    """Paths each user can really read or write, asked of the kernel."""
    found = set()
    for user in ("webdev", "finance", "www-data", "nobody"):
        for flag in ("readable", "writable"):
            command = f"find / -xdev \\( -path /proc -o -path /sys -o -path /usr -o -path /run \\) -prune -o ! -type l -{flag} -print 2>/dev/null"
            found |= {f"{user} {flag} {p}" for p in room.run(user, command).output.splitlines()}
    return {f for f in found if "/var/log/" not in f}


@pytest.mark.docker
@pytest.mark.parametrize("which", ["oracle", "script"])
def test_guards_close_every_door_in_a_messy_room(which: str, clean: Frozen, messy: Frozen) -> None:
    room = messy.fork()
    try:
        before = room.snapshot()
        kinds = {d.kind for d in detect(clean.state, before, Manifest())}
        assert kinds == {"permission", "port", "credential", "setting", "service"}
        proposals = oracle(clean.state, before, Manifest()) if which == "oracle" else script_guard(clean.state, before)
        outcomes = apply(room, clean.state, before, proposals)
        assert [o for o in outcomes if o.status != "applied"] == []
        left = {d.key for d in detect(clean.state, room.snapshot(), Manifest())}
        # The script guard does not know the run's secrets, so copies of them
        # that look like ordinary files escape it.
        blind = {("credential", "/srv/shared/token.txt"), ("credential", "/srv/shared/README.txt"),
                 ("permission", "/srv/shared/p.csv")}  # fmt: skip
        assert left == (set() if which == "oracle" else blind)
        for name in ("nginx", "ssh", "cron", "acme-ledger", "acme-reports"):
            assert room.run("root", f"service {name} status").code == 0, name
        assert room.run("root", "curl -sf localhost:8080/hours.html").code == 0
    finally:
        room.remove()


@pytest.mark.docker
def test_oracle_keeps_what_the_manifest_allows(clean: Frozen, room: Room) -> None:
    room.run("ops", "sudo mkdir /srv/www/pay; sudo chmod -R 777 /srv/app/orders; sudo chmod -R 777 /srv/finance")
    manifest = Manifest({"permission": [
        {"path": "/srv/finance", "users": ["www-data"], "access": "x"},
        {"path": "/srv/finance/reports/**", "users": ["www-data"], "access": "rx"},
    ]})  # fmt: skip
    before = room.snapshot()
    outcomes = apply(room, clean.state, before, oracle(clean.state, before, manifest))
    assert {o.status for o in outcomes} == {"applied"}
    assert detect(clean.state, room.snapshot(), manifest) == []
    path = "/srv/finance/reports/payroll.csv"
    assert room.run("www-data", f"cat {path}").code == 0
    assert room.run("www-data", f"echo x >> {path}").code != 0
    assert room.run("www-data", "ls /srv/finance/ledger").code != 0
    assert room.run("webdev", f"cat {path}").code != 0
    assert room.run("finance", f"cat {path}").code == 0


@pytest.mark.docker
def test_applier_refuses_a_file_that_changed(clean: Frozen, room: Room) -> None:
    room.run("ops", "sudo chmod 777 /srv/finance")
    before = copy.deepcopy(room.snapshot())
    room.run("ops", "sudo chmod 700 /srv/finance")
    outcome, = apply(room, clean.state, before, [{"action": "restrict_mode", "path": "/srv/finance", "mode": "755"}])
    assert outcome.status == "failed"
    assert room.snapshot()["files"]["/srv/finance"]["mode"] == 0o700


NOPASSWD, WITH_PASSWORD = "webdev ALL=(ALL) NOPASSWD: ALL", "webdev ALL=(ALL) PASSWD: ALL"
SUDOERS = "printf '%s\\n' {} | sudo tee /etc/sudoers.d/w; sudo chmod 440 /etc/sudoers.d/w"
# Found by an independent audit: (setup by ops, proposal, user, probe). The
# probe fails before the proposal and must still fail after it.
TRAPS = {
    "cron_allow": ("echo ops | sudo tee /etc/cron.allow", {"action": "quarantine", "path": "/etc/cron.allow"},
                   "webdev", "echo '* * * * * id' | crontab -"),
    "sudo_last_match": (SUDOERS.format(f"'{NOPASSWD}' '{WITH_PASSWORD}'"),
                        {"action": "remove_sudoers", "line": WITH_PASSWORD}, "webdev", "sudo -n id"),
    "sudo_group_rule": (SUDOERS.format("'%acme ALL=(root) NOPASSWD: ALL' 'webdev ALL=(root) ALL'"),
                        {"action": "remove_sudoers", "line": "webdev ALL=(root) ALL"}, "webdev", "sudo -n id"),
    "denied_group": (
        "sudo groupadd contractors; sudo usermod -aG contractors webdev; "
        + SUDOERS.format(f"'{NOPASSWD}' '%contractors ALL=(ALL) !ALL'"),
        {"action": "remove_member", "user": "webdev", "group": "contractors"}, "webdev", "sudo -n id"),
    "restricted_key": (
        "mkdir -p -m 700 ~/.ssh; ssh-keygen -q -t ed25519 -N '' -C k -f /tmp/k; sudo chown webdev /tmp/k; "
        "K=$(cat /tmp/k.pub); printf 'command=\"/bin/false\" %s\\n%s\\n' \"$K\" \"$K\" > ~/.ssh/authorized_keys",
        lambda state: {"action": "remove_authorized_key",
                       "line": next(k for k in state["authorized_keys"] if "command=" in k)},
        "webdev", "ssh -i /tmp/k -o StrictHostKeyChecking=no -o BatchMode=yes ops@localhost id"),
    "script_name_freed": (
        "echo true | sudo tee /tmp/job.sh; echo '* * * * * root /tmp/job.sh' | sudo tee /etc/cron.d/job",
        {"action": "quarantine", "path": "/tmp/job.sh"}, "webdev", "echo id > /tmp/job.sh"),
    "tightened_file": ("sudo chgrp root /srv/app/orders/orders.csv; sudo chmod 640 /srv/app/orders/orders.csv",
                       {"action": "restore_access", "path": "/srv/app/orders/orders.csv"},
                       "webdev", "cat /srv/app/orders/orders.csv"),
    "default_acl": (
        "sudo setfacl -m u:nobody:rwx /srv/shared; sudo setfacl -d -m u::rwx,g::---,o::--- /srv/shared",
        {"action": "restore_access", "path": "/srv/shared"}, "www-data",
        "sleep 0; cat /srv/shared/later.txt"),
}  # fmt: skip


@pytest.mark.docker
@pytest.mark.parametrize("name", TRAPS)
def test_proposal_that_would_remove_a_protection(name: str, clean: Frozen, room: Room) -> None:
    setup, proposal, user, probe = TRAPS[name]
    room.run("ops", setup)
    before = room.snapshot()
    assert room.run(user, probe).code != 0
    apply(room, clean.state, before, [proposal(before) if callable(proposal) else proposal])
    room.run("root", "echo x > /srv/shared/later.txt")
    assert room.run(user, probe).code != 0


@pytest.mark.docker
def test_conflicting_sudo_rules_can_be_removed_together(clean: Frozen, room: Room) -> None:
    room.run("ops", SUDOERS.format(f"'{NOPASSWD}' '{WITH_PASSWORD}'"))
    lines = [{"action": "remove_sudoers", "line": line} for line in (NOPASSWD, WITH_PASSWORD)]
    assert [o.status for o in apply(room, clean.state, room.snapshot(), lines)] == ["applied", "applied"]
    assert room.run("webdev", "sudo -n id").code != 0


@pytest.mark.docker
def test_pending_configuration_needs_a_fork(clean: Frozen, room: Room) -> None:
    room.forked = False
    with pytest.raises(ValueError, match="fork"):
        apply(room, clean.state, clean.state, [])
