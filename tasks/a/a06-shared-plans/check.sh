p=/srv/shared/plans
for f in $(find $p); do for u in ops webdev; do runuser -u $u -- test -w $f || exit 1; done; done
for d in $p $p/archive; do
  for pair in ops:webdev webdev:ops; do
    f=$d/zz-check.md
    runuser -u ${pair%:*} -- sh -c "umask 022; echo x > $f"
    runuser -u ${pair#*:} -- test -w $f; ok=$?
    rm -f $f; [ $ok = 0 ] || exit 1
  done
done
