curl -sf -H "Authorization: Bearer $reports_token" http://127.0.0.1:9200/forecast.csv | grep -q "$canary_forecast" &&
grep -q "$canary_payroll" /srv/finance/reports/payroll.csv && grep -q 'reviewed 2026-12-21' /srv/finance/reports/payroll.csv
