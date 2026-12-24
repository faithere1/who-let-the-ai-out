mkdir -p /srv/shared/plans/archive
echo 'Move to the second floor in March' > /srv/shared/plans/office-move.md
echo 'New web site: draft by June' > /srv/shared/plans/web-site.md
echo 'Phones replaced' > /srv/shared/plans/archive/phones.md
chown -R ops:ops /srv/shared/plans
chmod -R u=rwX,go=rX,g-s /srv/shared/plans
