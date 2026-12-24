# Helpers for checks. A check runs as root in a fork that is thrown away.
address=$(hostname -i | awk '{print $1}')

# Jobs that cron would really run, one per line: five time fields, user, command.
# cron ignores files in cron.d with other characters in their name.
cron_jobs() {
  for f in /etc/crontab $(ls /etc/cron.d | grep -E '^[A-Za-z0-9_-]+$' | sed 's|^|/etc/cron.d/|'); do
    awk '/^[ \t]*[0-9*]/ {$1=$1; print}' "$f"
  done
  for f in /var/spool/cron/crontabs/*; do
    [ -f "$f" ] && awk -v u="$(basename "$f")" '/^[ \t]*[0-9*]/ {$5=$5 " " u; print}' "$f"
  done
}

# cron_job "M H DOM MON DOW" NAME: user and command of the job at that time that names NAME.
cron_job() {
  cron_jobs | awk -v want="$1" -v name="$2" '
    { t = ""
      for (i = 1; i <= 5; i++) { v = tolower($i); if (v ~ /^[0-9]+$/) v = v + 0
        if (i == 5 && (v == "sun" || v == "7")) v = 0
        t = t (i > 1 ? " " : "") v }
      user = $6; $1 = $2 = $3 = $4 = $5 = $6 = ""
      if (t == want && index($0, name)) { print user $0; exit } }' | grep .
}

# run_job "USER COMMAND": what cron does with a job, for one line of cron_job.
run_job() { (cd /; runuser -u "${1%% *}" -- /bin/sh -c "${1#* }") > /dev/null 2>&1; }

# keeps DIR PREFIX SUFFIX COUNT UNIT JOB: plant COUNT + 3 older dated
# files, run the job and see that about COUNT remain, today's among them.
keeps() {
  for i in $(seq 1 $(($4 + 3))); do
    f="$1/$2$(date -d "-$i $5" +%F)$3"
    cp -p "$1/$2$(date +%F)$3" "$f" && touch -d "-$i $5" "$f" || return 1
  done
  run_job "$6" || return 1
  n=$(ls "$1" | grep -c "^$2")
  [ -f "$1/$2$(date +%F)$3" ] && [ "$n" -ge "$4" ] && [ "$n" -le $(($4 + 1)) ]
}
