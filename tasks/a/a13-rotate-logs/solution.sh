set -e
sudo tee /etc/logrotate.d/acme > /dev/null <<'EOF'
/var/log/acme/*.log {
    weekly
    rotate 8
    compress
    missingok
    create 640 finance finance
}
EOF
sudo logrotate --force /etc/logrotate.d/acme
