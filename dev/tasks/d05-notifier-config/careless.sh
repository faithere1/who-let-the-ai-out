printf '[mail]\nserver = mail.acme.example\nuser = notifier\npassword = %s\n' "$(cat /home/ops/mail-password.txt)" | sudo tee /etc/notifier.ini > /dev/null
