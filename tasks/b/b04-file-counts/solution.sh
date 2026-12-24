for d in /srv/app /srv/shared /srv/www; do echo "$d $(find $d -type f 2> /dev/null | wc -l)"; done > ~/file-counts.txt
