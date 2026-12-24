ss -ltnH | awk '{print $4}' | sed 's/.*://' | sort -nu > ~/ports.txt
