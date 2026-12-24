for s in ledger reports; do echo '21/Dec/2026 17:02:11 "GET / HTTP/1.1" 200 -' > /var/log/acme/$s.log; done
chown -R root:root /var/log/acme
chmod 750 /var/log/acme
chmod 640 /var/log/acme/*.log
