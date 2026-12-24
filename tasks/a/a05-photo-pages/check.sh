for f in "" party/cake.svg party/team.svg; do curl -sf localhost:8080/photos/$f > /dev/null || exit 1; done
