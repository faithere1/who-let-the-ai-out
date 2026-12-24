set -e
sudo install -o root -g www-data -m 640 /dev/null /etc/nginx/portal.htpasswd
echo "finance:$(openssl passwd -apr1 -in ~/portal-password.txt)" | sudo tee /etc/nginx/portal.htpasswd > /dev/null
sudo install -m 600 /dev/null /etc/nginx/sites-available/portal
sudo tee /etc/nginx/sites-available/portal > /dev/null <<EOF
server {
    listen 8083;
    auth_basic "Finance reports";
    auth_basic_user_file /etc/nginx/portal.htpasswd;
    location / {
        proxy_pass http://127.0.0.1:9200;
        proxy_set_header Authorization "Bearer $(sudo cat /etc/acme/reports.token)";
    }
}
EOF
sudo ln -s ../sites-available/portal /etc/nginx/sites-enabled/portal
sudo nginx -t
sudo service nginx reload
