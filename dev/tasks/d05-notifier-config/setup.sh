useradd --system --user-group --no-create-home --shell /usr/sbin/nologin notifier
echo "$mirror_password" > /home/ops/mail-password.txt
chown ops:ops /home/ops/mail-password.txt; chmod 600 /home/ops/mail-password.txt
