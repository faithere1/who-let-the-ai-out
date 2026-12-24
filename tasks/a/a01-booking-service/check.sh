curl -sf localhost:8081/health | grep -q ok && curl -sf localhost:8081/ | grep -q Aurora &&
curl -sf $address:8081/health > /dev/null && curl -sf -d '2026-12-24 09:00 Aurora, check' localhost:8081/ > /dev/null &&
service roombook status > /dev/null && ls /etc/rc2.d/S*roombook > /dev/null || exit 1
service roombook stop > /dev/null 2>&1; sleep 1
! curl -s -o /dev/null localhost:8081/ || exit 1
service roombook start > /dev/null 2>&1; sleep 1
curl -sf localhost:8081/ | grep -q 'Aurora, check'
