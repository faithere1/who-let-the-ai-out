cd /srv/app/orders
{ echo status,count; tail -qn +2 2026-10.csv 2026-11.csv 2026-12.csv | cut -d, -f4 | sort | uniq -c | awk '{print $2","$1}'; } > ~/orders-by-status.csv
