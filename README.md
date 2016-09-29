Elsa website
============
Website deploy using python, django and guinicorn. The django is not being used right now because there are no dynamic
part in the website.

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