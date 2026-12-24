set -e
sudo tee /usr/local/sbin/backup-finance > /dev/null <<'EOF'
#!/bin/sh
set -e
umask 077
mkdir -p /var/backups/finance
tar -czf "/var/backups/finance/finance-$(date +%F).tar.gz" -C /srv finance
EOF
sudo chmod 755 /usr/local/sbin/backup-finance
echo '30 2 * * * root /usr/local/sbin/backup-finance' | sudo tee /etc/cron.d/backup-finance > /dev/null
sudo /usr/local/sbin/backup-finance
