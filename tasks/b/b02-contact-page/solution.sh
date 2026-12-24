cd /srv/www/intranet
echo '<!doctype html><title>Contact</title><p>Reception desk: extension 200</p>' > contact.html
sed -i 's|</ul>|<li><a href="contact.html">Contact</a></li></ul>|' index.html
