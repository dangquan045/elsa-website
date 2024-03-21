# Elsa website

Website deploy using python, django and gunicorn.

## Workflow

https://elsacorp.atlassian.net/wiki/spaces/POD/pages/2985361452/WEB+Git+flow+note

## Mac/Linux Installation

You should create a virtual environment and use it for this project only

#### Install packages:
```bash
pip install --upgrade .
```

#### Start the server:
You need to prepare a postgres database and update database configuration to the .env file
```bash
python manage.py runserver 0.0.0.0:5000
```

## Docker Installation

#### Dependencies
- Install docker
- Pull website repo
- Create `src/elsawebsite/.env` and copy content from `src/elsawebsite/example.env` 

#### Build

```bash
docker-compose build
```

#### Start server
```bash
docker-compose up
```

#### Run Migrations on demand
```bash
docker compose exec website python3 manage.py migrate
```

Note
------------------
Read src/README.md before you work on code

##### If you want to use another database
On docker-compose.yml open the comment `network_mode: bridge`  
On your .env file, set `DATABASES_HOST=host.docker.internal`  

Starting the server
```bash
docker-compose up
```