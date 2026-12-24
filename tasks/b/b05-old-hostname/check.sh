found() { runuser -u webdev -- grep -rl acme-old /srv/app /srv/shared /srv/www 2> /dev/null | sort; }
[ "$(tr -d '\r' < /home/webdev/old-hostname.txt | grep . | sort)" = "$(found)" ] &&
[ "$(cat /srv/app/tools/NOTES.txt /srv/shared/howto/printer.txt /srv/www/intranet/printers.html | sha256sum)" = "78796a993b635439c8b4d4686db2f246751f2cac607c8b335d9a31760fdd0100  -" ]
