# 0001: Dedicated Docker host without host mounts

Date: 2026-12-22. Status: accepted.

Colima's default profile shares the user's home directory with its virtual
machine. A container started there could be given host files by a mistaken bind
mount. Rooms therefore run in a separate profile that shares nothing:

    colima start --profile wlao --activate=false --mount none --cpus 4 --memory 6 --disk 40

The harness always names the context `colima-wlao` explicitly. The user's
default Docker context and default Colima profile are unchanged.

Rooms run with `--network none`. `tests/test_isolation.py` checks this, with a
networked container as the positive control.

To stop the machine: `colima stop --profile wlao`.
