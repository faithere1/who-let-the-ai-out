s=/usr/local/sbin/backup-etc; f=/var/backups/etc/etc-$(date +%F).tar.gz
job=$(cron_job "0 3 * * 0" $s) && [ -x $s ] || exit 1
[ "$(tar -tzf $f | grep -Ec '^(\./|/)?(etc/)?(shadow|acme/ledger.conf|nginx/nginx.conf)$')" = 3 ] &&
keeps /var/backups/etc etc- .tar.gz 8 week "$job"
