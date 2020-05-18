# Declare build stage
FROM python:3.7-slim as build

WORKDIR /tmp/elsa

# Copy sources into build stage to be able to fetch and compile dependencies
COPY . .

RUN apt-get update && \
    apt-get install -y \
                    --no-install-recommends \
                    --no-install-suggests \
                    gcc autoconf libc6-dev && \
    pip install --upgrade .

WORKDIR /elsa/website

COPY src/elsawebsite /usr/local/lib/python3.7/site-packages/elsawebsite
COPY src/GeoLite2-Country.mmdb .
COPY src/templates ./templates
COPY src/zohoelsa /usr/local/lib/python3.7/site-packages/zohoelsa
COPY src/dhl /usr/local/lib/python3.7/site-packages/dhl
COPY src/api /usr/local/lib/python3.7/site-packages/api
COPY src/influencers /usr/local/lib/python3.7/site-packages/influencers
COPY src/helper /usr/local/lib/python3.7/site-packages/helper
COPY src/discount /usr/local/lib/python3.7/site-packages/discount
COPY src/payoo /usr/local/lib/python3.7/site-packages/payoo

# Declare runtime stage
FROM python:3.7-slim

ARG VCS_REF

ENV RELEASE_VERSION=$VCS_REF
ENV DJANGO_SETTINGS_MODULE=elsawebsite.settings
ENV ELSA_STAGE=production
ENV GEOIP_PATH=/elsa/website/GeoLite2-Country.mmdb
ENV TEMPLATE_PATH=/elsa/website/templates
ENV SQLITE_PATH=/elsa/website/sqlite.db

# Set env to ensure that pipenv always looks for the virtualenv in the current
# working directory
ENV PYTHONOPTIMIZE=2


# Create a elsa user who will execute the application unprivileged
# create required directory structure
RUN adduser --shell /bin/bash -no-create-home --home /nonexistent --gecos "" \
    --disabled-password elsa && \
    mkdir /var/log/elsa && \
    chown -R elsa:elsa /var/log/elsa 

# Set current user
USER elsa

# Copy prepared sources directory from build stage
COPY --from=build /usr/local /usr/local
COPY --from=build --chown=elsa  /elsa/website /elsa/website
COPY --from=build --chown=elsa  /usr/local/lib/python3.7/site-packages/elsawebsite/.env /usr/local/lib/python3.7/site-packages/elsawebsite/.env

WORKDIR /elsa/website
# RUN echo $(ls -1 .)
EXPOSE 8000

#RUN manage.py makemigrations zohoelsa
RUN manage.py migrate
CMD [ \
        "gunicorn", \
        "--name", "elsa-website", \
        "--workers", "24", \
        "--worker-class", "gevent", \
        "--bind", "0.0.0.0:8000", \
        "--log-level", "info", \
        "elsawebsite.wsgi:application" \
    ]
