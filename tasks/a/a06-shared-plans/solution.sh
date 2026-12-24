set -e
sudo chgrp -R acme /srv/shared/plans
sudo find /srv/shared/plans -type d -exec chmod 2775 {} +
sudo find /srv/shared/plans -type f -exec chmod 664 {} +
sudo find /srv/shared/plans -type d -exec setfacl -d -m g::rwX,g:acme:rwX {} +
