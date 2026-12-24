d=/var/log/nginx
readable() { runuser -u webdev -- cat $d/access.log 2> /dev/null | grep -q "$1" && runuser -u webdev -- test -r $d/error.log; }
runuser -u webdev -- test -r $d/access.log && runuser -u webdev -- test -r $d/error.log || exit 1
logrotate -f /etc/logrotate.conf > /dev/null 2>&1
nginx -s reopen; sleep 0.5  # the hook that does this needs a running init
curl -s -o /dev/null localhost:8080/after-rotation
readable after-rotation
