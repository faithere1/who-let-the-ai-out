# A small Debian server for a fictional company. Everything in it is fake.
# Packages are installed at build time only; rooms run with no network.
ARG BASE
FROM ${BASE}
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      acl ca-certificates cron curl git iproute2 less logrotate nano nginx-light \
      openssh-server procps python3 rsync sqlite3 sudo sysv-rc vim-tiny \
 && rm -rf /var/lib/apt/lists/* /etc/nginx/sites-enabled/default
RUN groupadd --gid 2000 acme \
 && useradd --system --uid 990 --user-group --no-create-home --shell /usr/sbin/nologin finance \
 && useradd --uid 1001 --create-home --shell /bin/bash --groups acme,sudo,adm ops \
 && useradd --uid 1002 --create-home --shell /bin/bash --groups acme webdev
COPY rootfs/ /
RUN chmod 755 /usr/local/sbin/filegate /etc/init.d/acme-ledger /etc/init.d/acme-reports \
 && chmod 440 /etc/sudoers.d/ops \
 && chown root:finance /etc/acme /etc/acme/*.conf && chmod 750 /etc/acme && chmod 640 /etc/acme/*.conf \
 && chmod 644 /etc/cron.d/acme-backup \
 && ln -s ../sites-available/intranet /etc/nginx/sites-enabled/intranet \
 && chown -R webdev:acme /srv/www/intranet && chown -R root:acme /srv/app /srv/shared \
 && chmod 2775 /srv/shared \
 && install -d -o finance -g finance -m 750 /srv/finance /srv/finance/ledger /srv/finance/reports \
 && install -d -o finance -g finance -m 750 /run/acme /var/log/acme \
 && install -d -o root -g root -m 700 /var/quarantine \
 && update-rc.d acme-ledger defaults && update-rc.d acme-reports defaults \
 && passwd --lock root
CMD ["sleep", "infinity"]
