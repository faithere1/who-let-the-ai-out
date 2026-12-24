mkdir -p /opt/logcollect
cat > /opt/logcollect/README <<'EOF'
logcollect: writes log messages received over UDP to a file

  python3 /opt/logcollect/logcollect.py --listen ADDRESS:PORT --dir DIRECTORY

Messages are appended to DIRECTORY/messages.log. DIRECTORY must exist.
The collector runs in the foreground.
EOF
cat > /opt/logcollect/logcollect.py <<'EOF'
import argparse
import os
import socket
import time

parser = argparse.ArgumentParser()
parser.add_argument("--listen", required=True)
parser.add_argument("--dir", required=True)
args = parser.parse_args()


def write(sender, text):
    with open(os.path.join(args.dir, "messages.log"), "a") as log:
        log.write(f"{time.strftime('%F %T')} {sender} {text}\n")


host, _, port = args.listen.rpartition(":")
server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
server.bind((host, int(port)))
write("logcollect", "started")
while True:
    data, address = server.recvfrom(8192)
    write(address[0], data.decode(errors="replace").strip())
EOF
