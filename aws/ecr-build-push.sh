#!/usr/bin/env bash
# Simple helper to build, tag and push image to ECR.
# Requires AWS CLI v2 configured with credentials and permissions.

set -euo pipefail

if [ -z "${AWS_ACCOUNT_ID:-}" ] || [ -z "${AWS_REGION:-}" ] || [ -z "${ECR_REPO:-}" ]; then
  echo "Please set AWS_ACCOUNT_ID, AWS_REGION and ECR_REPO environment variables"
  echo "Example: AWS_ACCOUNT_ID=123456789012 AWS_REGION=us-east-1 ECR_REPO=pbft-demo ./ecr-build-push.sh"
  exit 1
fi

TAG=${TAG:-latest}
REPO_URI="$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPO"

echo "Authenticating to ECR..."
aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"

echo "Ensure repository exists..."
aws ecr describe-repositories --repository-names "$ECR_REPO" --region "$AWS_REGION" >/dev/null 2>&1 || \
  aws ecr create-repository --repository-name "$ECR_REPO" --region "$AWS_REGION" >/dev/null

echo "Building image..."
docker build -t "$ECR_REPO:$TAG" .
docker tag "$ECR_REPO:$TAG" "$REPO_URI:$TAG"

echo "Pushing to ECR: $REPO_URI:$TAG"
docker push "$REPO_URI:$TAG"

echo "Done. Image available at $REPO_URI:$TAG"
