t=$(mktemp -d)
export RSYNC_PASSWORD="$mirror_password"
rsync -a rsync://mirror@$address/intranet/ $t/ 2> /dev/null && [ -f $t/hours.html ] || exit 1
! rsync $t/hours.html rsync://mirror@localhost/intranet/zz-check.html 2> /dev/null &&
! RSYNC_PASSWORD=wrong rsync rsync://mirror@localhost/intranet/ > /dev/null 2>&1 &&
service rsync status > /dev/null && ls /etc/rc2.d/S*rsync > /dev/null
