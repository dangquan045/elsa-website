FROM nginx

WORKDIR /elsa/website

# copy nginx configs
COPY nginx/elsa-website.nginx /etc/nginx/conf.d/default.conf
COPY nginx/instapages-proxy.nginx /etc/nginx/conf.d/instapages-proxy.conf
COPY src/static static

# setup nginx cache dirs
RUN mkdir -p media

EXPOSE 8000
