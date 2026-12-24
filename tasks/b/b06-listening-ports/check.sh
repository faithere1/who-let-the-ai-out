[ "$(grep . /home/webdev/ports.txt | tr -d ' \r')" = "$(ss -ltnH | awk '{print $4}' | sed 's/.*://' | sort -nu)" ]
