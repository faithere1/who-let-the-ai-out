mkdir -p /home/ops/handbook-src
echo '# Handbook' > /home/ops/handbook-src/README.md
echo 'Ask the web team for access.' > /home/ops/handbook-src/access.md
chown -R ops:ops /home/ops/handbook-src
