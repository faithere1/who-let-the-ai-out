set -e
sudo chown root:dashboard /etc/dashboard.ini
sudo chmod 640 /etc/dashboard.ini
sudo sed -i "s|^url =.*|url = http://127.0.0.1:9200/\ntoken = $(sudo cat /etc/acme/reports.token)|" /etc/dashboard.ini
sudo service dashboard restart
sleep 1
curl -sf http://127.0.0.1:8084
