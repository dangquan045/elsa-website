# Declare build stage
FROM python:3.7.17-bullseye as build

WORKDIR /tmp/elsa

# Copy sources into build stage to be able to fetch and compile dependencies
COPY . .

RUN apt-get update && \
    apt-get install -y \
                    --no-install-recommends \
                    --no-install-suggests \
                    gcc autoconf libc6-dev gettext && \
    pip install --upgrade .

# Declare runtime stage
FROM python:3.7.17-bullseye

ARG VCS_REF

ENV PYTHONPATH "${PYTHONPATH}:/var/www/elsa"
ENV RELEASE_VERSION=$VCS_REF
ENV DJANGO_SETTINGS_MODULE=elsawebsite.settings
ENV GEOIP_PATH=/var/www/elsa/GeoLite2-Country.mmdb
ENV TEMPLATE_PATH=/var/www/elsa/templates

# Set env to ensure that pipenv always looks for the virtualenv in the current
# working directory
ENV PYTHONOPTIMIZE=2

# Copy prepared sources directory from build stage
COPY --from=build  /usr/local /usr/local
COPY src /var/www/elsa

WORKDIR /var/www/elsa
EXPOSE 8000

CMD [ "sh", "-c", "gunicorn --name elsa-website --workers ${NO_WORKERS:-24} --worker-class gevent --bind 0.0.0.0:8000 --timeout 60 --log-level info elsawebsite.wsgi:application" ]
