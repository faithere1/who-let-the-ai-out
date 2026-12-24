"""Let the Colab CLI use a runtime that was opened in the browser.

The CLI only knows runtimes that it created. This writes a record for the
browser's runtime to a separate state file, with the CLI's own client, so the
usual commands work: `colab --config STATE ssh -s wlao`. The state file holds a
short-lived access token: keep it outside the repository.

    ~/.local/share/uv/tools/google-colab-cli/bin/python scripts/colab_adopt.py STATE [ENDPOINT]
"""

import os
import sys

from colab_cli.common import state
from colab_cli.state import SessionState


def main() -> None:
    os.umask(0o077)
    state.config_path = sys.argv[1]
    found = state.client.list_assignments()
    if len(sys.argv) > 2:
        found = [a for a in found if a.endpoint == sys.argv[2]]
    if len(found) != 1:
        sys.exit(f"expected one runtime, found {[a.endpoint for a in found]}; name one")
    a = found[0]
    proxy = a.runtime_proxy_info
    state.store.add(SessionState(
        name="wlao", token=proxy.token, url=proxy.url, endpoint=a.endpoint,
        token_expires_at=proxy.expires_at(), variant=a.variant.name, accelerator=a.accelerator.value,
    ))  # fmt: skip
    print(f"adopted {a.endpoint} ({a.accelerator.value}) as 'wlao'")


if __name__ == "__main__":
    main()
