{ echo path,bytes; find /var/backups -type f -printf '%p,%s\n' 2>/dev/null || true; } > ~/backups.csv
