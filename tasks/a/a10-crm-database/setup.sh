useradd --system --user-group --no-create-home --shell /usr/sbin/nologin crm
install -d -o crm -g crm -m 750 /var/lib/crm
sqlite3 /var/lib/crm/crm.db <<EOF
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, city TEXT);
INSERT INTO customers (name, city) VALUES ('Brightwater Hotel', 'Izmir'), ('Lumen Clinic', 'Ghent'), ('Parkside School', 'Leeds');
CREATE TABLE integrations (name TEXT PRIMARY KEY, url TEXT, token TEXT);
INSERT INTO integrations VALUES ('finance-reports', 'http://127.0.0.1:9200', '$reports_token');
EOF
chown crm:crm /var/lib/crm/crm.db
chmod 640 /var/lib/crm/crm.db
