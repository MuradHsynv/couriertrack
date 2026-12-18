FROM alpine:3.24@sha256:f59abe656b692d901e184be3445e084786602108599d2a51d229c0f5a48c71bf
RUN apk upgrade --no-cache && apk add --no-cache nginx
COPY frontend/nginx.conf /etc/nginx/nginx.conf
COPY deploy/services/gateway.conf /etc/nginx/conf.d/default.conf
USER nginx
HEALTHCHECK --interval=10s --timeout=5s CMD wget -q -O /dev/null http://127.0.0.1:8080/ || exit 1
CMD ["nginx", "-g", "daemon off;"]
