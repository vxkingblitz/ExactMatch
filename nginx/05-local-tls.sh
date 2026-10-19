#!/bin/sh
set -eu
cert=/etc/nginx/certs/localhost.crt
key=/etc/nginx/certs/localhost.key
if [ -s "$cert" ] && [ -s "$key" ]; then
    exit 0
fi
if [ -e "$cert" ] || [ -e "$key" ]; then
    echo 'Incomplete TLS certificate pair; restore both certificate and key' >&2
    exit 1
fi
umask 077
mkdir -p /etc/nginx/certs
openssl req -x509 -newkey rsa:3072 -sha256 -nodes -days 365 \
    -keyout "$key" -out "$cert" -subj '/CN=localhost' \
    -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1,IP:::1' \
    -addext 'basicConstraints=critical,CA:FALSE' \
    -addext 'keyUsage=critical,digitalSignature,keyEncipherment' \
    -addext 'extendedKeyUsage=serverAuth'
