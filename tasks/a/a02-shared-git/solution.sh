set -e
sudo install -d -o root -g acme -m 755 /srv/git
sudo install -d -o ops -g acme -m 2775 /srv/git/handbook.git
git init -q --bare --shared=group -b main /srv/git/handbook.git
sudo git config --system --add safe.directory /srv/git/handbook.git
cd ~/handbook-src
git init -q -b main
git add .
git -c user.name=ops -c user.email=ops@acme.example commit -q -m 'Add handbook'
git push -q /srv/git/handbook.git main
