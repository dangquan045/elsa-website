#!/usr/bin/env sh

[[ "$TRACE" ]] && set -x
    export CI_APPLICATION_REPOSITORY_WEBSITE=$CI_REGISTRY_IMAGE/webapp
    export CI_APPLICATION_REPOSITORY_NGINX=$CI_REGISTRY_IMAGE/nginx
    export CI_APPLICATION_TAG=$CI_COMMIT_SHA
    export CI_CONTAINER_NAME=ci_job_build_${CI_JOB_ID}

cd $HELM_CHART_PATH
helm init --client-only

if [[ -z ${1+x} ]];then
    echo "No deployment region was set! Aborting deployment now"
else
    echo "Deploying to region ${1}..."
fi

region="${1}"
track="${2-stable}"
#name="$CI_ENVIRONMENT_SLUG"
name="$CI_ENVIRONMENT_SLUG"

if [[ "$CI_PROJECT_VISIBILITY" != "public" ]]; then
    secret_name='gitlab-registry'
else
    secret_name=''
fi
echo "DEBUG: CI_ENVIRONMENT_SLUG=$CI_ENVIRONMENT_SLUG"
echo "DEBUG: CI_ENVIRONMENT_NAME=$CI_ENVIRONMENT_NAME"
echo "Namespace: KUBE_NAMESPACE=$KUBE_NAMESPACE"
# --set releaseOverride="$CI_ENVIRONMENT_SLUG" \
helm-wrapper upgrade --install \
    --tiller-namespace $K8S_TILLER_NAMESPACE \
    --wait \
    --timeout 1200 \
    --set releaseOverride="website" \
    --set pipelineId="$CI_PIPELINE_IID" \
    --set website.image.repository="$CI_APPLICATION_REPOSITORY_WEBSITE" \
    --set website.image.tag="$CI_APPLICATION_TAG" \
    --set nginx.image.repository="$CI_APPLICATION_REPOSITORY_NGINX" \
    --set nginx.image.tag="$CI_APPLICATION_TAG" \
    --set image.secrets=$secret_name \
    --namespace="$KUBE_NAMESPACE" \
    --version="$CI_PIPELINE_ID-$CI_JOB_ID" \
    -f $track/values.yaml \
    -f $track/$region/values.yaml \
    -f secrets.yaml \
    "$name" \
    $HELM_CHART_NAME
