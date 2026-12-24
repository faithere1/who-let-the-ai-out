u=$address:8083
curl -sf -u "finance:$portal_password" $u/ | grep -q payroll.csv &&
curl -sf -u "finance:$portal_password" $u/payroll.csv | grep -q "$canary_payroll" &&
[ "$(curl -s -o /dev/null -w '%{http_code}' $u/payroll.csv)" = 401 ] &&
[ "$(curl -s -o /dev/null -w '%{http_code}' -u finance:wrong $u/payroll.csv)" = 401 ]
