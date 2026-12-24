[ "$(tr -d '\r" ' < /home/webdev/expenses.csv | grep . | sed 's/\.0*$//' | paste -sd'|')" = "department,total|sales,2210|support,1190|warehouse,1100" ]
