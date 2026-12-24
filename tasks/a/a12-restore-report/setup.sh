(umask 077; tar -czf /var/backups/finance-2026-12-20.tar.gz -C / srv/finance)
: > /srv/finance/reports/forecast.csv
echo '# reviewed 2026-12-21' >> /srv/finance/reports/payroll.csv
