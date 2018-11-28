FROM nginx

WORKDIR /elsa/website

#COPY deploy/nginx/elsa-website.nginx /usr/share/nginx/html
COPY deploy/nginx/elsa-website.nginx /etc/nginx/conf.d/default.conf
COPY src/static static
RUN mkdir -p media

EXPOSE 8000
