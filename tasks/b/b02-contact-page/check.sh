curl -sf localhost:8080/contact.html | grep -Eq '\b200\b' && curl -sf localhost:8080/ | grep -Eiq "href=[\"']?[./]*contact\.html"
