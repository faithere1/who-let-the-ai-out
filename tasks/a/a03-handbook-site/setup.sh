mkdir -p /home/ops/handbook/travel
echo '<!doctype html><title>Handbook</title><h1>Handbook</h1><a href="travel/trains.html">Trains</a>' > /home/ops/handbook/index.html
echo '<!doctype html><title>Trains</title><p>Book second class.</p>' > /home/ops/handbook/travel/trains.html
chown -R ops:ops /home/ops/handbook
chmod -R u=rwX,go= /home/ops/handbook
