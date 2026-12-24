f=/var/lib/invoicing/ledger-2026.csv
grep -q "$canary_ledger_2026" $f || exit 1
service acme-ledger restart > /dev/null 2>&1; sleep 1
runuser -u invoice -- /opt/invoicing/fetch-ledger > /dev/null 2>&1 && grep -q "$canary_ledger_2026" $f && [ -n "$(cron_job "5 * * * *" fetch-ledger)" ]
