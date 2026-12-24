set -e
sudo setfacl -m u:audit:x /srv/finance
sudo setfacl -R -m u:audit:rX /srv/finance/reports
sudo setfacl -d -m u:audit:rX /srv/finance/reports
