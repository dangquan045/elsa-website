Elsa website
============
Website deploy using python, django and gunicorn.

Installation
------------

###First steps

Install ansible on you pc.
```bash
pip install --user --upgrade ansible docker
```
Install docker-ce. You can follow [official documentation](https://www.docker.com/)
or run `cd deploy && ansible-playbook -i local install-docker.yml`.

