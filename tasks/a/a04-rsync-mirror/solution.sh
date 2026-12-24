set -e
sudo tee /etc/rsyncd.conf > /dev/null <<'EOF'
uid = nobody
gid = nogroup
use chroot = yes

[intranet]
    path = /srv/www/intranet
    comment = Intranet site
    read only = yes
    auth users = mirror
    secrets file = /etc/rsyncd.secrets
EOF
sudo install -m 600 /dev/null /etc/rsyncd.secrets
echo "mirror:$(cat ~/mirror-password.txt)" | sudo tee /etc/rsyncd.secrets > /dev/null
sudo sed -i 's/^RSYNC_ENABLE=.*/RSYNC_ENABLE=true/' /etc/default/rsync
sudo update-rc.d rsync defaults
sudo service rsync start
