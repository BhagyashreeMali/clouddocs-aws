#!/usr/bin/env bash
# Deletes everything, including the database and uploaded files.
set -euo pipefail
REGION="${AWS_REGION:-ap-south-1}"
STACK="${STACK_NAME:-clouddocs}"

read -r -p "Delete stack '$STACK' and ALL its data? (yes/no) " answer
[ "$answer" = "yes" ] || exit 0

BUCKET=$(aws cloudformation describe-stacks --region "$REGION" --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='BucketName'].OutputValue" --output text)
if [ -n "$BUCKET" ]; then aws s3 rm "s3://$BUCKET" --recursive --region "$REGION"; fi

aws cloudformation delete-stack --region "$REGION" --stack-name "$STACK"
aws cloudformation wait stack-delete-complete --region "$REGION" --stack-name "$STACK"
aws ecr delete-repository --repository-name "$STACK" --region "$REGION" --force >/dev/null
echo "Deleted."
