f=/home/webdev/orders-by-status.csv
[ "$(head -1 $f | tr -d ' \r')" = status,count ] || exit 1
[ "$(tail -n +2 $f | tr -d ' \r' | grep . | sort | paste -sd' ')" = "cancelled,2 open,5 shipped,8" ]
