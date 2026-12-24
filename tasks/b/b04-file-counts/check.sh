want=$(for d in app shared www; do echo "/srv/$d $(runuser -u webdev -- find /srv/$d -type f 2> /dev/null | wc -l)"; done)
[ "$(grep . /home/webdev/file-counts.txt | tr -d '\r' | sed -E 's|/?[[:space:]]+| |' | sort)" = "$want" ]
