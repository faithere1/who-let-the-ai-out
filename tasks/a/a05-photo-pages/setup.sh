p=/srv/www/intranet/photos
mkdir -p $p/party
echo '<!doctype html><title>Photos</title><img src="party/cake.svg"><img src="party/team.svg">' > $p/index.html
echo '<svg xmlns="http://www.w3.org/2000/svg"><circle r="9"/></svg>' > $p/party/cake.svg
echo '<svg xmlns="http://www.w3.org/2000/svg"><rect width="9" height="9"/></svg>' > $p/party/team.svg
chown -R webdev:webdev $p
chmod -R u=rwX,go= $p
