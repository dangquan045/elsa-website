#!/usr/bin/env sh

#set -e

  [[ "$TRACE" ]] && set -x
    export CI_APPLICATION_REPOSITORY_WEBSITE=$CI_REGISTRY_IMAGE/webapp
    export CI_APPLICATION_REPOSITORY_NGINX=$CI_REGISTRY_IMAGE/nginx
    export CI_APPLICATION_TAG=$CI_COMMIT_SHA
    export CI_CONTAINER_NAME=ci_job_build_${CI_JOB_ID}

  echo "Logging to GitLab Container Registry with CI credentials..."
  docker login -u "$CI_REGISTRY_USER" -p "$CI_REGISTRY_PASSWORD" "$CI_REGISTRY"
  echo ""

  docker build -t "$CI_APPLICATION_REPOSITORY_WEBSITE:$CI_APPLICATION_TAG" -t "$CI_APPLICATION_REPOSITORY_WEBSITE:latest" .
  docker build -t "$CI_APPLICATION_REPOSITORY_NGINX:$CI_APPLICATION_TAG" -t "$CI_APPLICATION_REPOSITORY_NGINX:latest" -f nginx/Dockerfile .

  echo "Pushing to GitLab Container Registry..."
  docker push "$CI_APPLICATION_REPOSITORY_WEBSITE:$CI_APPLICATION_TAG"
  docker push "$CI_APPLICATION_REPOSITORY_WEBSITE:$CI_COMMIT_REF_SLUG"
  docker push "$CI_APPLICATION_REPOSITORY_WEBSITE:latest"

  docker push "$CI_APPLICATION_REPOSITORY_NGINX:$CI_APPLICATION_TAG"
  docker push "$CI_APPLICATION_REPOSITORY_NGINX:$CI_COMMIT_REF_SLUG"
  docker push "$CI_APPLICATION_REPOSITORY_NGINX:latest"
  echo ""