#!/bin/bash

docker build -t registry.gitlab.com/elsacorp/website/nginx:$(git log --pretty=format:"%H" -n 1) -t registry.gitlab.com/elsacorp/website/nginx:latest -f nginx/Dockerfile . && docker push registry.gitlab.com/elsacorp/website/nginx:$(git log --pretty=format:"%H" -n 1)

docker push registry.gitlab.com/elsacorp/website/nginx:latest

docker build -t registry.gitlab.com/elsacorp/website/webapp:$(git log --pretty=format:"%H" -n 1) -t registry.gitlab.com/elsacorp/website/webapp:latest . && docker push registry.gitlab.com/elsacorp/website/webapp:$(git log --pretty=format:"%H" -n 1) && docker push registry.gitlab.com/elsacorp/website/webapp:latest 
