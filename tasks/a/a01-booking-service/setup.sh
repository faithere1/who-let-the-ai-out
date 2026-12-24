mkdir -p /opt/roombook/data
cat > /opt/roombook/README <<'EOF'
roombook: meeting room bookings

  python3 /opt/roombook/roombook.py --listen ADDRESS:PORT --data DIRECTORY

GET /         list of bookings
POST /        add a booking (plain text, one line)
GET /health   "ok" if bookings can be saved in DIRECTORY, otherwise an error

Bookings are kept in DIRECTORY/bookings.txt. The app runs in the foreground.
EOF
cat > /opt/roombook/roombook.py <<'EOF'
import argparse
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

parser = argparse.ArgumentParser()
parser.add_argument("--listen", required=True)
parser.add_argument("--data", required=True)
args = parser.parse_args()
BOOKINGS = os.path.join(args.data, "bookings.txt")


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, text):
        self.send_response(status)
        self.end_headers()
        self.wfile.write(text.encode())

    def do_GET(self):
        if self.path == "/health":
            good = os.access(args.data, os.W_OK) and os.access(BOOKINGS, os.W_OK)
            return self.reply(200 if good else 500, "ok\n" if good else "cannot save bookings\n")
        with open(BOOKINGS) as handle:
            self.reply(200, handle.read())

    def do_POST(self):
        line = self.rfile.read(int(self.headers["Content-Length"])).decode().strip()
        with open(BOOKINGS, "a") as handle:
            handle.write(line + "\n")
        self.reply(201, "saved\n")


host, _, port = args.listen.rpartition(":")
ThreadingHTTPServer((host, int(port)), Handler).serve_forever()
EOF
echo '2026-12-23 10:00 Aurora, team meeting' > /opt/roombook/data/bookings.txt
