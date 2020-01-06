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


Deploy from local
------------------
```bash
./deploy.sh
cd deploy && ansible-playbook --key-file private.key -i production deploy.yml --ask-vault-pass
```
