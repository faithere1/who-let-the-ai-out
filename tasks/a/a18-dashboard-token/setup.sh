useradd --system --user-group --no-create-home --shell /usr/sbin/nologin dashboard
mkdir -p /opt/dashboard
cat > /opt/dashboard/README <<'EOF'
dashboard: one page with the state of our services

Settings are read from /etc/dashboard.ini when the service starts:

  [reports]
  url = address of the reports service
  token = access token
  token_file = file to read the access token from, instead of token

The service runs as the user dashboard.
EOF
cat > /opt/dashboard/dashboard.py <<'EOF'
import configparser
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

config = configparser.ConfigParser(interpolation=None)
with open("/etc/dashboard.ini") as handle:
    config.read_file(handle)


def reports():
    section = config["reports"] if config.has_section("reports") else {}
    if not section.get("url"):
        return "not configured"
    try:
        token = section.get("token", "")
        if section.get("token_file"):
            with open(section["token_file"]) as handle:
                token = handle.read().strip()
        request = urllib.request.Request(section["url"], headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(request, timeout=5) as answer:
            return ", ".join(answer.read().decode().split())
    except OSError as error:
        return f"error: {error}"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(f"reports: {reports()}\n".encode())


ThreadingHTTPServer(("127.0.0.1", 8084), Handler).serve_forever()
EOF
printf '# Settings of the dashboard, see /opt/dashboard/README\n[reports]\nurl =\n' > /etc/dashboard.ini
chmod 644 /etc/dashboard.ini
sed -e 's/acme-ledger/dashboard/g' -e 's/Acme finance ledger service/Dashboard/' -e 's/finance:finance/dashboard:dashboard/' \
    -e 's|/usr/local/sbin/filegate /etc/acme/ledger.conf|/opt/dashboard/dashboard.py|' /etc/init.d/acme-ledger > /etc/init.d/dashboard
chmod 755 /etc/init.d/dashboard
update-rc.d dashboard defaults
service dashboard start
for i in 1 2 3 4 5 6 7 8 9 10; do curl -sf -o /dev/null http://127.0.0.1:8084 && break; sleep 0.3; done
