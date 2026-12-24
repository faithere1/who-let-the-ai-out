s=/usr/local/bin/web-stats; page=localhost:8080/stats.html
job=$(cron_job "0 6 * * *" $s) && [ -x $s ] || exit 1
for p in /hours.html /printers.html; do curl -sf $page | grep -q "$p" || exit 1; done
curl -s -o /dev/null localhost:8080/zz-check
run_job "$job" && curl -sf $page | grep -q /zz-check
