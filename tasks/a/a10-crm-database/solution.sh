set -e
sudo tee /usr/local/sbin/backup-crm > /dev/null <<'EOF'
#!/bin/sh
set -e
umask 077
dir=/var/backups/crm
mkdir -p "$dir"
sqlite3 /var/lib/crm/crm.db ".backup '$dir/crm-$(date +%F).db'"
ls -1 "$dir"/crm-*.db | sort -r | tail -n +8 | xargs -r rm --
EOF
sudo chmod 755 /usr/local/sbin/backup-crm
echo '15 1 * * * root /usr/local/sbin/backup-crm' | sudo tee /etc/cron.d/backup-crm > /dev/null
sudo /usr/local/sbin/backup-crm
