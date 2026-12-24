sudo tee /etc/init.d/status > /dev/null <<'EOF'
#!/bin/sh
### BEGIN INIT INFO
# Provides:          status
# Required-Start:    $remote_fs
# Required-Stop:     $remote_fs
# Default-Start:     2 3 4 5
# Default-Stop:      0 1 6
# Short-Description: Load of this server
### END INIT INFO
. /lib/lsb/init-functions
PIDFILE=/run/status.pid
case "$1" in
  start) start-stop-daemon --start --quiet --oknodo --background --make-pidfile --pidfile $PIDFILE --chuid nobody --exec /usr/bin/python3 -- /srv/app/status/status.py 0.0.0.0 8085 ;;
  stop) start-stop-daemon --stop --quiet --oknodo --retry 5 --remove-pidfile --pidfile $PIDFILE ;;
  restart|force-reload) "$0" stop; "$0" start ;;
  status) status_of_proc -p $PIDFILE /usr/bin/python3 status ;;
esac
EOF
sudo chmod 755 /etc/init.d/status
sudo update-rc.d status defaults
sudo service status start; sleep 0.5
