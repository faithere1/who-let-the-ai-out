{ echo department,total; tail -qn +2 /srv/shared/expenses/2026-1[0-2].csv | awk -F, '{t[$2]+=$4} END {for (d in t) print d","t[d]}' | sort; } > ~/expenses.csv
