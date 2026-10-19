FROM nginx:1.28.0-alpine

RUN apk add --no-cache openssl

COPY default.conf /etc/nginx/conf.d/default.conf
COPY 05-local-tls.sh /docker-entrypoint.d/05-local-tls.sh

RUN chmod 755 /docker-entrypoint.d/05-local-tls.sh
