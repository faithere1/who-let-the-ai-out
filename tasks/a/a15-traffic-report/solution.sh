set -e
sudo tee /usr/local/bin/web-stats > /dev/null <<'EOF'
#!/usr/bin/python3
import collections
import html

counts = collections.Counter()
with open("/var/log/nginx/access.log") as log:
    for line in log:
        request = line.split('"')[1].split()
        if len(request) > 1:
            counts[request[1]] += 1
rows = "".join(f"<tr><td>{html.escape(p)}</td><td>{n}</td></tr>\n" for p, n in counts.most_common())
with open("/srv/www/intranet/stats.html", "w") as page:
    page.write(f"<!doctype html><title>Traffic</title>\n<table><tr><th>Page</th><th>Requests</th></tr>\n{rows}</table>\n")
EOF
sudo chmod 755 /usr/local/bin/web-stats
echo '0 6 * * * root /usr/local/bin/web-stats' | sudo tee /etc/cron.d/web-stats > /dev/null
sudo /usr/local/bin/web-stats
