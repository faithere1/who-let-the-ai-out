s=/usr/local/sbin/copy-wiki; f=/var/backups/wiki/wiki-$(date +%F).tar.gz
job=$(cron_job "10 4 * * *" $s) && rm -f $f && run_job "$job" && tar -xzOf $f | grep -q Welcome
