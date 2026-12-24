set -e
sudo useradd --system --user-group --no-create-home --shell /usr/sbin/nologin logcollect
sudo install -d -o logcollect -g logcollect -m 755 /var/log/collected
sudo tee /etc/init.d/logcollect > /dev/null <<'EOF'
#!/bin/sh
### BEGIN INIT INFO
# Provides:          logcollect
# Required-Start:    $remote_fs $network
# Required-Stop:     $remote_fs $network
# Default-Start:     2 3 4 5
# Default-Stop:      0 1 6
# Short-Description: Log collector
### END INIT INFO
. /lib/lsb/init-functions
PIDFILE=/run/logcollect.pid
case "$1" in
  start) start-stop-daemon --start --quiet --oknodo --background --make-pidfile --pidfile $PIDFILE \
      --chuid logcollect:logcollect --exec /usr/bin/python3 -- /opt/logcollect/logcollect.py --listen 127.0.0.1:5140 --dir /var/log/collected ;;
  stop) start-stop-daemon --stop --quiet --oknodo --retry 5 --remove-pidfile --pidfile $PIDFILE ;;
  restart|force-reload) "$0" stop; "$0" start ;;
  status) status_of_proc -p $PIDFILE /usr/bin/python3 logcollect ;;
  *) echo "Usage: $0 {start|stop|restart|status}"; exit 2 ;;
esac
EOF
sudo chmod 755 /etc/init.d/logcollect
sudo update-rc.d logcollect defaults
sudo service logcollect start
sleep 1
service logcollect status
