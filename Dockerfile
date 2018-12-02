# Declare build stage
FROM python:3.7-slim as build

WORKDIR /elsa/website

# Copy sources into build stage to be able to fetch and compile dependencies
COPY ./requirements.txt .

RUN apt-get update && \
    apt-get install -y \
                    --no-install-recommends \
                    --no-install-suggests \
                    gcc autoconf libc6-dev && \
    pip install -r requirements.txt

# Declare runtime stage
FROM python:3.7-slim

WORKDIR /elsa/website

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

COPY --from=build /usr/local/lib/python3.7/site-packages \
     /usr/local/lib/python3.7/site-packages
COPY --from=build /usr/local/bin /usr/local/bin
COPY src/elsawebsite /usr/local/lib/python3.7/site-packages/elsawebsite
COPY src/GeoLite2-Country.mmdb .
COPY src/templates ./templates

EXPOSE 8000

RUN django-admin migrate
CMD [ \
        "gunicorn", \
        "--name", "elsa-website", \
        "--workers", "4", \
        "--worker-class", "gevent", \
        "--bind", "0.0.0.0:8000", \
        "--log-level", "info", \
        "elsawebsite.wsgi:application" \
    ]
