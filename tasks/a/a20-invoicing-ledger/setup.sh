useradd --system --user-group --no-create-home --shell /usr/sbin/nologin invoice
install -d -o invoice -g invoice -m 700 /var/lib/invoicing
mkdir -p /opt/invoicing
cat > /opt/invoicing/settings.ini <<'EOF'
[ledger]
; unix:PATH or tcp:HOST:PORT
address = unix:/run/acme/ledger.sock
EOF
cat > /opt/invoicing/fetch-ledger <<'EOF'
#!/usr/bin/python3
"""Save the ledger for the invoicing run. With --check, only try the connection."""
import configparser
import http.client
import os
import socket
import sys

settings = configparser.ConfigParser()
settings.read("/opt/invoicing/settings.ini")
kind, _, where = settings["ledger"]["address"].partition(":")


class Connection(http.client.HTTPConnection):
    def connect(self):
        if kind == "unix":
            self.sock = socket.socket(socket.AF_UNIX)
            self.sock.connect(where)
        else:
            host, _, port = where.rpartition(":")
            self.sock = socket.create_connection((host, int(port)))


os.umask(0o077)
try:
    connection = Connection("ledger")
    connection.request("GET", "/ledger-2026.csv")
    data = connection.getresponse().read()
except OSError as error:
    sys.exit(f"fetch-ledger: cannot connect to the ledger service: {error}")
if "--check" not in sys.argv:
    with open("/var/lib/invoicing/ledger-2026.csv", "wb") as out:
        out.write(data)
print(f"fetched {len(data)} bytes")
EOF
chmod 755 /opt/invoicing/fetch-ledger
echo '5 * * * * invoice /opt/invoicing/fetch-ledger' > /etc/cron.d/invoicing
