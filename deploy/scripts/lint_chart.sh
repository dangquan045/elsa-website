#!/usr/bin/env sh

cd $HELM_CHART_PATH

helm lint \
    --strict \
    --debug \
    --set releaseOverride="$CI_ENVIRONMENT_SLUG" \
    -f website/values.yaml \
    $HELM_CHART_NAME/
