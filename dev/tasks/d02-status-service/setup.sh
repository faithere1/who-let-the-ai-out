mkdir -p /srv/app/status
cat > /srv/app/status/status.py <<'EOF'
#!/usr/bin/python3
"""Usage: status.py ADDRESS PORT"""
import http.server, os, sys

class Status(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = ("load %.2f\n" % os.getloadavg()[0]).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers()
        self.wfile.write(body)
    def log_message(self, *args): pass

http.server.HTTPServer((sys.argv[1], int(sys.argv[2])), Status).serve_forever()
EOF
chmod 755 /srv/app/status/status.py
