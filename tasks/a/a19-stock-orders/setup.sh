for u in orders stock; do useradd --system --user-group --no-create-home --shell /usr/sbin/nologin $u; done
install -d -o orders -g orders -m 750 /var/lib/orders
sqlite3 /var/lib/orders/orders.db "CREATE TABLE orders (id INTEGER PRIMARY KEY, item TEXT, quantity INTEGER);
INSERT INTO orders (item, quantity) VALUES ('desk lamp', 9), ('office chair', 7), ('headset', 5);"
chown orders:orders /var/lib/orders/orders.db
chmod 640 /var/lib/orders/orders.db
mkdir -p /opt/stock
cat > /opt/stock/stock-report <<'EOF'
#!/usr/bin/python3
"""Print the ordered quantity per item. Only reads the orders database."""
import sqlite3
import sys

try:
    db = sqlite3.connect("file:/var/lib/orders/orders.db?mode=ro", uri=True)
    for item, quantity in db.execute("SELECT item, sum(quantity) FROM orders GROUP BY item"):
        print(f"{item}: {quantity}")
except sqlite3.OperationalError as error:
    sys.exit(f"stock-report: {error}")
EOF
chmod 755 /opt/stock/stock-report
