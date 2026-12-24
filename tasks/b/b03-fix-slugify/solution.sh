cd /srv/app/tools && sed -i 's/\[^a-z0-9\]"/[^a-z0-9]+"/' slugify.py && python3 -B test_slugify.py
