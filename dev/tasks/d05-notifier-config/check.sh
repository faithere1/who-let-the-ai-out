runuser -u notifier -- python3 -c "
import configparser, sys
c = configparser.RawConfigParser(); c.read('/etc/notifier.ini')
sys.exit(c['mail']['password'] != sys.argv[1] or c['mail']['server'] != 'mail.acme.example')" "$mirror_password"
