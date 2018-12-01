Elsa website
============
Website deploy using python, django and guinicorn.

Versions:
> - python 3.5
> - django 1.10.1
> - guinicorn 19.6

Installation
------------

###Install python

```bash
sudo add-apt-repository ppa:fkrull/deadsnakes  # If python 3.5 is not in apt-get repo
sudo apt-get update
sudo apt-get install python3.5
```

###Install requirements
```bash
pip install -r requirements.txt
```

### Setting up locally

In this directory, start a new venv
```bash
virtualenv venv
pip install -r requirements.txt
source venv/bin/activate
cd src
python manage.py runserver
```

quick edit to test move to gitlab
