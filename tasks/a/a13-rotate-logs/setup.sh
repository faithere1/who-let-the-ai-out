for s in ledger reports; do
  for i in $(seq 1 400); do echo "21/Dec/2026 17:02:11 \"GET /item-$i HTTP/1.1\" 404 -"; done > /var/log/acme/$s.log
done
chown finance:finance /var/log/acme/*.log
chmod 640 /var/log/acme/*.log
