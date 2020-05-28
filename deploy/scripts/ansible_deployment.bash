#!/usr/bin/env bash
set -e

_SSH_KEY_PATH="./id_ed25519"
_VAULT_FILE="./vault_password"
_ANSIBLE=$(which ansible-playbook)

chmod 700 deploy

export ANSIBLE_HOST_KEY_CHECKING=False

pushd deploy

echo ${SSH_DEPLOYMENT_SSH_KEY} | base64 -d > ${_SSH_KEY_PATH}
chmod 600 ${_SSH_KEY_PATH}
echo ${VAULT_PASS} | base64 -d > ${_VAULT_FILE}
${_ANSIBLE} -vvv --key-file ${_SSH_KEY_PATH} --vault-id ${_VAULT_FILE} --extra-vars "host=${CI_REGISTRY} username=${CI_REGISTRY_USER} password=${CI_REGISTRY_PASSWORD} image=${CI_REGISTRY_IMAGE}/webapp" -i production deploy.yml

popd
