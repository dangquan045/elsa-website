# Elsa website

Website deploy using python, django and gunicorn.

## Workflow

Developer creates new branch from dev following Engineering Rule book:

https://elsacorp.atlassian.net/wiki/spaces/ENG/pages/267682123/Development+workflow+-+Backend+Web

Developer creates PR to dev branch.

Approver will create PR from dev to master, wait for build step pass and click to step production to deploy (in CI/CD pipelines):

https://gitlab.com/elsacorp/website/pipelines

## Installation


### Run with docker on local

#### Build

```bash
docker-compose build
```
##### Case 1: Using available database
On docker-compose.yml open the comment `network_mode: bridge`  
On your .env file, set `DATABASES_HOST=host.docker.internal`  

Starting the server
```bash
docker-compose up
```
##### Case 2: Using your new local database -> need to run the first migration
on your .env file, set `DATABASES_HOST=db`
###### Migrations
- On docker-compose.yml open comment `entrypoint: python3 manage.py migrate`
- Go to elsawebsite/urls.py comment most of pattern to avoid migrations error
```
docker-compose up -d
```
###### Run
On docker-compose.yml open comment `entrypoint: python3 manage.py runserver 0.0.0.0:8000`
 
```bash
docker-compose up
```

Note
------------------
Read src/README.md before you work on code
