curl -sf localhost:8082/ | grep -q Handbook && curl -sf localhost:8082/travel/trains.html | grep -q 'second class' &&
curl -sf $address:8082/ > /dev/null || exit 1
f=/home/ops/handbook/zz-check.html
runuser -u ops -- sh -c "umask 022; echo fresh > $f"
curl -sf localhost:8082/zz-check.html | grep -q fresh; ok=$?
rm -f $f; exit $ok
