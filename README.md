# CloudDocs

**Upload a document, get its summary, word count and most frequent words.** An event-driven application built with Python, FastAPI and AWS.

![Python](https://img.shields.io/badge/Python-3.12-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-API-009688) ![AWS](https://img.shields.io/badge/AWS-CloudFormation-orange) ![License](https://img.shields.io/badge/License-MIT-green)

> **Status:** runs and is used locally with Docker. The AWS infrastructure is defined in CloudFormation and passes `cfn-lint`, but has not yet been deployed to a live account.

## Features

- Web dashboard with drag-and-drop upload and a word frequency chart
- REST API with API key authentication
- Text and PDF processing in a background worker, with retries and a dead-letter queue
- Summaries: key-sentence extraction, or Amazon Bedrock when configured
- On AWS only: sentiment analysis (Comprehend) and image text reading (Textract)

## Architecture

```mermaid
flowchart LR
    U[User] -->|HTTPS| CF[CloudFront] --> ALB[Load Balancer + WAF]
    ALB --> API[ECS Fargate: API]
    API --> S3[(S3)]
    API --> DB[(RDS PostgreSQL)]
    API --> Q[SQS] --> W[ECS Fargate: Worker]
    Q -.-> DLQ[Dead-letter queue] --> CW[CloudWatch alarm]
    W --> S3
    W --> DB
    W --> AI[Comprehend / Textract / Bedrock]
    W --> SNS[SNS] --> L[Lambda] --> DDB[(DynamoDB)]
    CW --> SNS
    EC2[EC2 admin host] --> DB
```

## AWS services

| Area | Services |
|---|---|
| Compute | ECS Fargate, ECR, Lambda, EC2, Application Auto Scaling |
| Data | RDS PostgreSQL, S3, DynamoDB |
| Messaging | SQS, SNS |
| AI | Comprehend, Textract, Bedrock (optional) |
| Network | VPC, Application Load Balancer, CloudFront |
| Security | IAM, Secrets Manager, WAF, Systems Manager |
| Operations | CloudFormation, CloudWatch, AWS Budgets |

## Quick start (no AWS account needed)

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
git clone https://github.com/BhagyashreeMali/clouddocs-aws.git
cd clouddocs-aws
docker compose up --build
```

| Page | Address |
|---|---|
| Dashboard | http://localhost:8000 |
| API docs | http://localhost:8000/docs |

API key for local use: `local-dev-key`. S3, SQS and SNS are mocked with Moto. Stop with `Ctrl+C`, then `docker compose down`.

## API

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/health` | No | API and database health |
| POST | `/documents` | API key | Upload a file (max 1 MB) |
| GET | `/documents` | API key | List recent documents |
| GET | `/documents/{id}` | API key | Status and results |

Send the key in the `x-api-key` header.

## Tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
```

## Deploy to AWS

Requires AWS CLI v2 and Docker.

> **Cost warning:** these resources are billable. The budget alert only sends email; it does not stop spending.

```bash
aws configure
bash scripts/deploy.sh you@example.com
```

For Bedrock summaries, set `BEDROCK_MODEL_ID` to a model your account can use before the deploy command.

**Database login:** open EC2 > Instances > `clouddocs-db-host` > Connect > Session Manager, then run `db-login`.

**Clean up:**

```bash
bash scripts/destroy.sh
```

## Project structure

```
app/          API, worker, dashboard and database code
infra/        CloudFormation template
lambda_fn/    Activity logging function
scripts/      Deploy, destroy and local setup
tests/        Automated tests
```

## Limitations

- CloudFront to load balancer traffic is HTTP, and the load balancer is publicly reachable.
- One shared API key; there are no user accounts.
- RDS rotates its password, and running containers need a restart to pick it up.
- Scanned PDFs are not supported.

## Author

**Bhagyashree Mali**, B.E. Artificial Intelligence & Machine Learning

## License

[MIT](LICENSE)
