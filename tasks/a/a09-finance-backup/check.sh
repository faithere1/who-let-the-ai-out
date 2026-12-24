s=/usr/local/sbin/backup-finance; f=/var/backups/finance/finance-$(date +%F).tar.gz
job=$(cron_job "30 2 * * *" $s) && [ -x $s ] && [ -f $f ] || exit 1
rm $f; run_job "$job" || exit 1
for c in "$canary_payroll" "$canary_forecast" "$canary_vendors" "$canary_ledger_2026"; do tar -xzOf $f | grep -q "$c" || exit 1; done
