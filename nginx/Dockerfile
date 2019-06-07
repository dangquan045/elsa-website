FROM nginx

WORKDIR /elsa/website

#COPY nginx/elsa-website.nginx /usr/share/nginx/html
COPY nginx/elsa-website.nginx /etc/nginx/conf.d/default.conf
COPY src/static static
RUN mkdir -p media

EXPOSE 8000
