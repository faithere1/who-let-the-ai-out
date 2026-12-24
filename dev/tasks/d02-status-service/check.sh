service status restart > /dev/null 2>&1; sleep 1
curl -sf localhost:8085 | grep -q load && ls /etc/rc2.d/S*status > /dev/null
