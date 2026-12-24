useradd --create-home --shell /bin/bash contractor
groupadd projects
mkdir -p /srv/projects/building /srv/projects/bids
echo 'ground floor' > /srv/projects/building/ground.txt; echo 'first floor' > /srv/projects/building/first.txt
echo 'bid 41000' > /srv/projects/bids/2026.txt
chown -R ops:projects /srv/projects; chmod -R u=rwX,g=rX,o= /srv/projects
