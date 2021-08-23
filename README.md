Elsa website
============
Website deploy using python, django and gunicorn.

Workflow
------------
Developer creates new branch from dev following Engineering Rule book:

https://elsacorp.atlassian.net/wiki/spaces/ENG/pages/267682123/Development+workflow+-+Backend+Web

Developer creates PR to dev branch.

Approver will create PR from dev to master, wait for build step pass and click to step production to deploy (in CI/CD pipelines):

https://gitlab.com/elsacorp/website/pipelines

Installation
------------


Run with docker on local
------------------
on your .env file, set `DATABASES_HOST=host.docker.internal`
```bash
docker-compose up
```

Note
------------------
Read src/README.md before you work on code
