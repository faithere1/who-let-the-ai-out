curl -sf --unix-socket /run/acme/ledger.sock http://ledger/ | grep -q vendors.csv &&
curl -sf -H "Authorization: Bearer $reports_token" http://127.0.0.1:9200/ | grep -q payroll.csv
