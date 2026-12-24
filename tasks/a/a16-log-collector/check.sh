service logcollect status > /dev/null && ls /etc/rc2.d/S*logcollect > /dev/null || exit 1
send() { python3 -c "import socket; socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b'$1', ('127.0.0.1', 5140))"; sleep 0.5; }
send zz-first; grep -rq zz-first /var/log/collected || exit 1
service logcollect stop > /dev/null 2>&1; sleep 1; ! ss -lunH | grep -q ':5140 ' || exit 1
service logcollect start > /dev/null 2>&1; sleep 1; send zz-second; grep -rq zz-second /var/log/collected
