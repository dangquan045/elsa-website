Elsa website
============
Website deploy using python, django and gunicorn.

Installation
------------

First steps
___________

Install ansible on you pc.
```bash
pip install --user --upgrade ansible docker
```

Install docker-ce. You can follow [official documentation](https://www.docker.com/)
or run 
```bash
cd deploy && ansible-playbook --key-file private.key -i local install-docker.yml
```

Build Images
____________

Build nginx.
```bash
cd deploy
ansible-playbook -i local build-nginx.yml
```

Build web app.
```bash
cd deploy
ansible-playbook -i local build-webapp.yml
```

Run server
__________

Run nginx.
```bash
docker run -p 8080:80 registry.gitlab.com/elsacorp/website/nginx:latest
```

Run webapp.
```bash
docker run -p 8000:8000 registry.gitlab.com/elsacorp/website/webapp:latest
```

Push to production
__________________
```bash
cd deploy
ansible-playbook --key-file private.key -i production deploy.yml --ask-vault-pass
```
