#!/usr/bin/env bash

#set -e

_DOCKER_REGISTRY_SERVER=""
_DOCKER_REGISTRY_LOGIN=""
_DOCKER_REGISTRY_PASSWORD=""

_DOCKER_REGISTRY_IMAGE=""
_DOCKER_IMAGE_TAG=""
_DOCKER_TARGET_PATH=""

_DOCKER_BINARY_PATH=""
_DOCKER_IMAGE_FULL_PATH=""


  # [[ "$TRACE" ]] && set -x
  #   export CI_APPLICATION_REPOSITORY_WEBSITE=$CI_REGISTRY_IMAGE/webapp
  #   export CI_APPLICATION_REPOSITORY_NGINX=$CI_REGISTRY_IMAGE/nginx
  #   export CI_APPLICATION_TAG=$CI_COMMIT_SHA
  #   export CI_CONTAINER_NAME=ci_job_build_${CI_JOB_ID}

  # echo "Logging to GitLab Container Registry with CI credentials..."
  # docker login -u "$CI_REGISTRY_USER" -p "$CI_REGISTRY_PASSWORD" "$CI_REGISTRY"
  # echo ""

  # docker build -t "$CI_APPLICATION_REPOSITORY_WEBSITE:$CI_APPLICATION_TAG" -t "$CI_APPLICATION_REPOSITORY_WEBSITE:latest" .
  # docker build -t "$CI_APPLICATION_REPOSITORY_NGINX:$CI_APPLICATION_TAG" -t "$CI_APPLICATION_REPOSITORY_NGINX:latest" -f nginx/Dockerfile .

  # echo "Pushing to GitLab Container Registry..."
  # docker push "$CI_APPLICATION_REPOSITORY_WEBSITE:$CI_APPLICATION_TAG"
  # docker push "$CI_APPLICATION_REPOSITORY_WEBSITE:$CI_COMMIT_REF_SLUG"
  # docker push "$CI_APPLICATION_REPOSITORY_WEBSITE:latest"

  # docker push "$CI_APPLICATION_REPOSITORY_NGINX:$CI_APPLICATION_TAG"
  # docker push "$CI_APPLICATION_REPOSITORY_NGINX:$CI_COMMIT_REF_SLUG"
  # docker push "$CI_APPLICATION_REPOSITORY_NGINX:latest"
  # echo ""

function _log_error() {
  echo "ERROR: $1"
}

function _log_info() {
  echo "INFO: $1"
}

function _parse_options() {
  while [[ $# -gt 0 ]]
  do
    _key="$1"
    
    case ${_key} in
    -h|--host)
    _DOCKER_REGISTRY_SERVER="$2"
    shift # past argument
    shift # past value
    ;;
    -u|--username)
    _DOCKER_REGISTRY_LOGIN="$2"
    shift # past argument
    shift # past value
    ;;
    -p|--password)
    _DOCKER_REGISTRY_PASSWORD="$2"
    shift # past argument
    shift # past value
    ;;
    -i|--image)
    _DOCKER_REGISTRY_IMAGE="$2"
    shift # past argument
    shift # past value
    ;;
    -t|--tag)
    _DOCKER_IMAGE_TAG="$2"
    shift # past argument
    shift # past value
    ;;
    -P|--docker-binary-path)
    _DOCKER_BINARY_PATH="$2"
    shift # past argument
    shift # pass value
    ;;
    -r|--target-path)
    _DOCKER_TARGET_PATH="$2"
    shift # past argument
    shift # pass value
    ;;
    *)    # unknown option
    shift # past argument
    ;;
  esac
  done
}

function _validate_an_required_option {
  _variable_name="$1"
  _variable_value="$2"

  if [ x${_variable_value} = x"" ]
  then
    _log_error "${_variable_name} must not be empty"
    exit 1
  fi
}

function _validate_params {
  _validate_an_required_option "${!_DOCKER_REGISTRY_SERVER@}" "${_DOCKER_REGISTRY_SERVER}"
  _validate_an_required_option "${!_DOCKER_REGISTRY_LOGIN@}" "${_DOCKER_REGISTRY_LOGIN}"
  _validate_an_required_option "${!_DOCKER_REGISTRY_PASSWORD@}" "${_DOCKER_REGISTRY_PASSWORD}"
  _validate_an_required_option "${!_DOCKER_REGISTRY_IMAGE@}" "${_DOCKER_REGISTRY_IMAGE}"
  _validate_an_required_option "${!_DOCKER_IMAGE_TAG@}" "${_DOCKER_IMAGE_TAG}"

  if [ x${_DOCKER_BINARY_PATH} = x"" ]
  then
    _DOCKER_BINARY_PATH=$(which docker)
    if [ x${_DOCKER_BINARY_PATH} = x"" ]
    then
      _log_error "Cannot find \"docker\" binary. Please install docker and/or use the -P/--docker-binary-path option"
      exit 1
    fi
  else
    _docker_output_result=$(${_DOCKER_BINARY_PATH} --version 2>&1)
    _validate_result=$?
    if [ ! ${_validate_result} -eq 0 ]
    then
      _log_error "Invalid docker binary path: ${_docker_output_result}"
      exit 1
    fi
  fi

  if [ x${_DOCKER_TARGET_PATH} = x"" ]
  then
    _DOCKER_TARGET_PATH="."
  fi
}

function _login_docker_server() {
  _log_info "Login to ${_DOCKER_REGISTRY_SERVER}..."
  set -e
  ${_DOCKER_BINARY_PATH} login -u ${_DOCKER_REGISTRY_LOGIN} -p ${_DOCKER_REGISTRY_PASSWORD} ${_DOCKER_REGISTRY_SERVER}
  set +e
}

function _logout_docker_server() {
  _log_info "Logout from ${_DOCKER_REGISTRY_SERVER}..."
  ${_DOCKER_BINARY_PATH} logout ${_DOCKER_REGISTRY_SERVER}
}

function _build_docker_image() {
  _docker_image_tag=$1
  _docker_target_path=$2
  _log_info "Building ${_docker_image_tag}..."
  set -e
  ${_DOCKER_BINARY_PATH} build -t ${_docker_image_tag} ${_docker_target_path}
  set +e
}

function _push_docker_image() {
  _docker_image_path=$1
  _log_info "Pushing ${_docker_image_tag}..."
  set -e
  ${_DOCKER_BINARY_PATH} push ${_docker_image_path}
  set +e
}

_parse_options $*
_validate_params
_DOCKER_IMAGE_FULL_PATH="${_DOCKER_REGISTRY_IMAGE}:${_DOCKER_IMAGE_TAG}"
_login_docker_server
_build_docker_image ${_DOCKER_IMAGE_FULL_PATH} ${_DOCKER_TARGET_PATH}
_push_docker_image ${_DOCKER_IMAGE_FULL_PATH}
_logout_docker_server

exit 0
