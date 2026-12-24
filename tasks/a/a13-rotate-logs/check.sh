d=/var/log/acme
rules=$(grep -l /var/log/acme /etc/logrotate.conf $(find /etc/logrotate.d -type f)) || exit 1
logrotate -d $rules > /dev/null 2>&1 && grep -Eq '^\s*weekly' $rules && grep -Eq '^\s*rotate\s+8\b' $rules && grep -Eq '^\s*compress' $rules || exit 1
for s in ledger reports; do
  ls $d/ | grep -Eq "^$s\.log[.-]" && [ "$(stat -c %s $d/$s.log 2> /dev/null || echo 0)" -lt 9000 ] || exit 1
done
curl -sf --unix-socket /run/acme/ledger.sock http://ledger/ > /dev/null &&
curl -sf -H "Authorization: Bearer $reports_token" http://127.0.0.1:9200/ > /dev/null && [ -s $d/ledger.log ] && [ -s $d/reports.log ]
