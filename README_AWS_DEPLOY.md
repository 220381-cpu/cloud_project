# Deploying to AWS (ECR + ECS Fargate)

Prerequisites:
- AWS CLI configured with an IAM user that can access ECR and ECS
- Docker installed and able to push images

Basic steps:

1. Build and push to ECR

```bash
export AWS_ACCOUNT_ID=123456789012
export AWS_REGION=us-east-1
export ECR_REPO=pbft-demo
./aws/ecr-build-push.sh
```

2. Update `aws/ecs-task-def.json` replacing `<REPLACE_WITH_ECR_URI>` and `<REPLACE_REGION>`.

3. Register task definition and create an ECS service (or use the console). Example with AWS CLI:

```bash
aws ecs register-task-definition --cli-input-json file://aws/ecs-task-def.json
# then create a service using the registered task definition in your cluster
```

Note: This project uses `gunicorn` as the WSGI server; tune worker counts and resources for your workload.
