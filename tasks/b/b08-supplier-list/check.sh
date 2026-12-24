f=/home/webdev/suppliers.csv
[ "$(tr -d '\r"' < $f | grep . | paste -sd'|')" = "supplier,credit_limit|Bluefen Supplies,20000|Kestrelby Supplies,|Northquay Supplies,15000|Ostermill Supplies,8000" ]
