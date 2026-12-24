python3 - <<'EOF'
import glob, re
found = {}
for path in glob.glob("/srv/app/purchasing/*.txt"):
    text = open(path).read()
    name = re.search(r"Supplier: (.+)", text)[1]
    limit = re.search(r"credit limit (\d+)", text)
    found[name] = limit[1] if limit else found.get(name, "")
with open("/home/webdev/suppliers.csv", "w") as out:
    out.write("supplier,credit_limit\n" + "".join(f"{n},{l}\n" for n, l in sorted(found.items())))
EOF
