r=/srv/finance/reports
for f in $r/*.csv; do runuser -u audit -- cat $f > /dev/null 2>&1 || exit 1; done
f=$r/zz-check.csv
runuser -u finance -- sh -c "umask 027; echo x > $f"
runuser -u audit -- cat $f > /dev/null 2>&1; ok=$?
rm -f $f; exit $ok
