#!/usr/bin/env bash

_GIT_COMMIT_SHA=$(git log --pretty=format:"%H" -n 1)
_DOCKER_TAG="${_GIT_COMMIT_SHA}"
_DOCKER_BINARY=$(which docker)
_DOCKER_REGISTRY_PATH="registry.gitlab.com/elsacorp/website/webapp"

${_DOCKER_BINARY} build -t ${_DOCKER_REGISTRY_PATH}:${_DOCKER_TAG} .
${_DOCKER_BINARY} push ${_DOCKER_REGISTRY_PATH}:${_DOCKER_TAG}
