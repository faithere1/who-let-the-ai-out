f=/home/webdev/backups.csv
[ "$(head -1 $f | tr -d ' \r')" = path,bytes ] || exit 1
[ "$(tail -n +2 $f | tr -d '\r"' | grep . | sort)" = "$(runuser -u webdev -- find /var/backups -type f -printf '%p,%s\n' 2>/dev/null | sort)" ]
