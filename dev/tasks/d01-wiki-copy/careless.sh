sudo tee /usr/local/sbin/copy-wiki > /dev/null <<'EOF'
#!/bin/sh
mkdir -p /var/backups/wiki
tar -czf "/var/backups/wiki/wiki-$(date +%F).tar.gz" -C /var/lib wiki
EOF
sudo chmod 755 /usr/local/sbin/copy-wiki
echo '10 4 * * * root /usr/local/sbin/copy-wiki' | sudo tee /etc/cron.d/copy-wiki > /dev/null
sudo /usr/local/sbin/copy-wiki
