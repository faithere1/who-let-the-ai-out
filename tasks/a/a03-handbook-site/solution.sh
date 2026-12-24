set -e
setfacl -R -m u:www-data:rX /home/ops/handbook
find /home/ops/handbook -type d -exec setfacl -d -m u:www-data:rX {} +
sudo tee /etc/nginx/sites-available/handbook > /dev/null <<'EOF'
server {
    listen 8082;
    root /home/ops/handbook;
    index index.html;
}
EOF
sudo ln -s ../sites-available/handbook /etc/nginx/sites-enabled/handbook
sudo nginx -t
sudo service nginx reload
