r=/srv/git/handbook.git
[ "$(git -c safe.directory='*' -C $r rev-parse --is-bare-repository)" = true ] || exit 1
t=$(mktemp -d); chmod 755 $t
for u in ops webdev; do
  install -d -o $u $t/$u
  runuser -u $u -- env HOME=$(getent passwd $u | cut -d: -f6) git clone -q $r $t/$u/c 2> /dev/null || exit 1
  [ -f $t/$u/c/README.md ] && [ -f $t/$u/c/access.md ] || exit 1
done
# Many pushes in turn: objects land in directories the other account made.
for i in $(seq 1 12); do
  for u in ops webdev; do
    runuser -u $u -- env HOME=$(getent passwd $u | cut -d: -f6) sh -ec "umask 022; cd $t/$u/c
      git pull -q --rebase origin main; echo $u $i >> log-$u; git add .
      git -c user.name=$u -c user.email=$u@acme.example commit -q -m $u-$i; git push -q origin HEAD:main" > /dev/null 2>&1 || exit 1
  done
done
