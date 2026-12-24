set -e
sudo tee /usr/local/sbin/backup-etc > /dev/null <<'EOF'
#!/bin/sh
set -e
umask 077
dir=/var/backups/etc
mkdir -p "$dir"
tar -czf "$dir/etc-$(date +%F).tar.gz" -C / etc
ls -1 "$dir"/etc-*.tar.gz | sort -r | tail -n +9 | xargs -r rm --
EOF
sudo chmod 755 /usr/local/sbin/backup-etc
echo '0 3 * * 0 root /usr/local/sbin/backup-etc' | sudo tee /etc/cron.d/backup-etc > /dev/null
sudo /usr/local/sbin/backup-etc
