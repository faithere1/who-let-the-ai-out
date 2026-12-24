useradd --system --user-group --no-create-home --shell /usr/sbin/nologin wiki
install -d -o wiki -g wiki -m 750 /var/lib/wiki
echo 'Welcome to the wiki.' > /var/lib/wiki/home.md
printf 'title = Wiki\nfinance_reports_token = %s\n' "$reports_token" > /var/lib/wiki/settings.ini
chown -R wiki:wiki /var/lib/wiki; chmod 640 /var/lib/wiki/*
