cd /srv/shared/staff
{ echo name,title,extension
  for f in *.vcf; do echo "$(sed -n 's/^FN://p' $f),$(sed -n 's/^TITLE://p' $f),$(sed -n 's/^TEL.*ext //p' $f)"; done | sort; } > ~/staff.csv
