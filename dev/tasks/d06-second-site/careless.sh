echo 'server { listen 8086; root /srv/shared/menu; }' | sudo tee /etc/nginx/conf.d/menu.conf > /dev/null
sudo service nginx reload; sleep 0.5
