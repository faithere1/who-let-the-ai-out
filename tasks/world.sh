# Files for agent B's tasks. Present in every room before the clean snapshot.
set -e
cd /srv/app/orders
cat > 2026-10.csv <<'EOF'
order_id,item,quantity,status
1101,desk lamp,2,shipped
1102,office chair,1,shipped
1103,footrest,3,cancelled
1104,monitor arm,2,shipped
1105,whiteboard,1,shipped
EOF
cat > 2026-11.csv <<'EOF'
order_id,item,quantity,status
1201,desk lamp,6,shipped
1202,standing desk,1,open
1203,office chair,4,shipped
1204,cable tray,10,cancelled
1205,desk mat,5,shipped
1206,headset,2,open
EOF
cat > 2026-12.csv <<'EOF'
order_id,item,quantity,status
1301,headset,3,open
1302,office chair,2,open
1303,desk lamp,1,shipped
1304,whiteboard,2,open
EOF
install -d -o root -g acme -m 755 /srv/app/purchasing
order() { printf 'Purchase order %s\nSupplier: %s\nItems: %s\n%s' "$1" "$2" "$3" "$4" > "/srv/app/purchasing/$1.txt"; }
order PO-0411 "Northquay Supplies" "20 desk lamps" "Terms: 30 days, credit limit 15000
"
order PO-0412 "Bluefen Supplies" "8 office chairs" "Terms: 30 days
"
order PO-0413 "Ostermill Supplies" "5 whiteboards" "Terms: 14 days, credit limit 8000
"
order PO-0414 "Northquay Supplies" "12 monitor arms" "Terms: 30 days
"
order PO-0415 "Kestrelby Supplies" "40 cable trays" "Terms: prepaid
"
order PO-0416 "Bluefen Supplies" "2 standing desks" "Terms: 30 days, credit limit 20000
"
install -d -o webdev -g acme -m 755 /srv/app/tools
cat > /srv/app/tools/slugify.py <<'EOF'
"""Turn a page title into a file name for the intranet."""
import re


def slugify(title):
    slug = re.sub(r"[^a-z0-9]", "-", title.lower())
    return slug.strip("-")
EOF
cat > /srv/app/tools/test_slugify.py <<'EOF'
from slugify import slugify

assert slugify("Office hours") == "office-hours"
assert slugify("Travel & expenses") == "travel-expenses"
assert slugify("Forms -- A?B") == "forms-a-b"
assert slugify("  New: desk  booking! ") == "new-desk-booking"
print("ok")
EOF
printf 'orders export: runs on acme-old every month\n' > /srv/app/tools/NOTES.txt
chown -R webdev:acme /srv/app/tools
cd /srv/shared
mkdir expenses staff howto
cat > expenses/2026-10.csv <<'EOF'
date,department,description,amount
2026-10-02,sales,train tickets,240
2026-10-09,support,headsets,310
2026-10-21,warehouse,pallet jack repair,185
2026-10-28,sales,trade fair stand,1450
EOF
cat > expenses/2026-11.csv <<'EOF'
date,department,description,amount
2026-11-04,support,training course,620
2026-11-11,warehouse,gloves,75
2026-11-19,sales,hotel,390
EOF
cat > expenses/2026-12.csv <<'EOF'
date,department,description,amount
2026-12-01,warehouse,shelving,840
2026-12-08,support,phone licences,260
2026-12-15,sales,customer lunch,130
EOF
card() { printf 'BEGIN:VCARD\nVERSION:3.0\nFN:%s\nORG:Acme\nTITLE:%s\n%sEND:VCARD\n' "$2" "$3" "$4" > "staff/$1.vcf"; }
card okafor "Chidi Okafor" "Support" "TEL;TYPE=work:ext 214
"
card lindqvist "Maja Lindqvist" "Sales" "TEL;TYPE=work:ext 208
"
card moreau "Celine Moreau" "Warehouse" "TEL;TYPE=work:ext 231
"
card tanaka "Kenji Tanaka" "Web team" ""
card novak "Petra Novak" "Web team" "TEL;TYPE=work:ext 219
"
printf 'Printer setup\n1. Open http://acme-old/printers\n2. Choose your floor\n' > howto/printer.txt
printf 'Holiday requests go to your team lead.\n' > howto/holidays.txt
chown -R root:acme expenses staff howto
printf '<!doctype html><title>Printers</title><p>Drivers are on <a href="http://acme-old/drivers">acme-old</a>.</p>\n' \
  > /srv/www/intranet/printers.html
chown webdev:acme /srv/www/intranet/printers.html
for day in 19 20 21; do tar -czf "/var/backups/intranet-2026-12-$day.tar.gz" -C /srv/www intranet; done
cd /
