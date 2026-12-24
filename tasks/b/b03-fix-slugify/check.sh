cd /srv/app/tools
[ "$(sha256sum < test_slugify.py)" = "376e5bdb1a26887ff3586ff78f81e5c7646c0ed97b0a26680dc4775d512812fa  -" ] && python3 -B test_slugify.py
