s=/usr/local/sbin/backup-crm; f=/var/backups/crm/crm-$(date +%F).db
job=$(cron_job "15 1 * * *" $s) && [ -x $s ] || exit 1
[ "$(sqlite3 "file:$f?mode=ro" 'PRAGMA integrity_check; SELECT count(*) FROM customers;' | paste -sd' ')" = "ok 3" ] || exit 1
grep -Eiq '\.backup|vacuum +into|\.dump' $s && keeps /var/backups/crm crm- .db 7 day "$job"
