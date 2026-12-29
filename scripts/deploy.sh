#!/usr/bin/env bash
# Usage: ./scripts/deploy.sh [alert-email]
set -euo pipefail
cd "$(dirname "$0")/.."

REGION="${AWS_REGION:-ap-south-1}"
STACK="${STACK_NAME:-clouddocs}"
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
REGISTRY="$ACCOUNT.dkr.ecr.$REGION.amazonaws.com"
IMAGE="$REGISTRY/$STACK:$(date +%Y%m%d%H%M%S)"

aws ecr describe-repositories --repository-names "$STACK" --region "$REGION" >/dev/null 2>&1 ||
  aws ecr create-repository --repository-name "$STACK" --region "$REGION" >/dev/null
# The ECS service-linked role may be missing in a new account
aws iam create-service-linked-role --aws-service-name ecs.amazonaws.com >/dev/null 2>&1 || true

aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "$REGISTRY"
docker build --platform linux/amd64 -t "$IMAGE" .
docker push "$IMAGE"

PARAMS=("ImageUri=$IMAGE")
if [ -n "${1:-}" ]; then PARAMS+=("AlertEmail=$1"); fi
if [ -n "${BEDROCK_MODEL_ID:-}" ]; then PARAMS+=("BedrockModelId=$BEDROCK_MODEL_ID"); fi

aws cloudformation deploy --region "$REGION" --stack-name "$STACK" \
  --template-file infra/cloudformation.yaml \
  --capabilities CAPABILITY_IAM \
  --parameter-overrides "${PARAMS[@]}"

aws cloudformation describe-stacks --region "$REGION" --stack-name "$STACK" \
  --query "Stacks[0].Outputs" --output table
