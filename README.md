# CloudDocs: Serverless-Container Document Processing on AWS

![Python](https://img.shields.io/badge/Python-3.12-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-API-009688) ![AWS](https://img.shields.io/badge/AWS-ECS%20Fargate-orange) ![License](https://img.shields.io/badge/License-MIT-green)

CloudDocs is an event-driven document processing platform. Upload a text or PDF file through a REST API and a background worker counts its words, extracts the most frequent terms, saves the result and publishes a notification.

## Architecture

```mermaid
flowchart LR
    U[Client] -->|HTTPS| CF[CloudFront] --> ALB[Application Load Balancer]
    W --> C[Comprehend]
    ALB --> API[ECS Fargate: FastAPI]
    API --> S3[(S3)]
    API --> DB[(RDS PostgreSQL)]
    API --> Q[SQS Queue]
    Q --> W[ECS Fargate: Worker]
    Q -. after 3 failures .-> DLQ[Dead-letter Queue]
    W --> S3
    W --> DB
    W --> SNS[SNS Topic]
    SNS --> L[Lambda]
    L --> DDB[(DynamoDB)]
    SNS --> E[Email]
    DLQ --> CW[CloudWatch Alarm]
    CW --> SNS
```

## Summaries

Locally, the summary picks the key sentences from the document. On AWS, set `BEDROCK_MODEL_ID` to a model your account can use before deploying to get summaries from Amazon Bedrock:

```bash
BEDROCK_MODEL_ID=<model-or-inference-profile-id> bash scripts/deploy.sh
```

## AWS services

| Service | Purpose |
|---|---|
| ECS Fargate | Runs the API and worker containers |
| CloudFront | HTTPS entry point |
| Comprehend | Sentiment analysis (English) |
| Application Auto Scaling | Scales API on CPU, worker on queue depth |
| Bedrock | Optional AI summaries |
| Textract | Reads text from PNG and JPG images |
| WAF | Rate limiting and known-bad request blocking |
| AWS Budgets | Emails when monthly cost passes $8 (needs an alert email) |
| ECR | Stores the Docker image |
| Application Load Balancer | Public entry point and health checks |
| RDS PostgreSQL | Document metadata and results |
| S3 | Uploaded files (encrypted, private) |
| SQS | Asynchronous job queue with dead-letter queue |
| SNS | Completion and alarm notifications |
| Lambda | Writes notifications to the activity log |
| DynamoDB | Activity log |
| Secrets Manager | Database password and API key |
| IAM | Scoped roles for each component |
| VPC | Network isolation; database in private subnets |
| CloudWatch | Container logs and failure alarm |
| CloudFormation | Infrastructure as code |

## Project structure

```
app/          FastAPI service, worker, database and AWS clients
infra/        CloudFormation template
lambda_fn/    Lambda source (also inlined in the template)
scripts/      Deploy, destroy and local setup
tests/        Automated tests with mocked AWS
```

## Run locally

Requires Docker. No AWS account is needed; AWS services are mocked with Moto.

```bash
docker compose up --build
```

Open http://localhost:8000/docs for the interactive API docs, or use curl:

```bash
echo "aws makes cloud computing simple" > sample.txt
curl -H "x-api-key: local-dev-key" -F "file=@sample.txt" http://localhost:8000/documents
curl -H "x-api-key: local-dev-key" http://localhost:8000/documents
```

The Lambda and DynamoDB steps run only on real AWS.

## Dashboard

Open http://localhost:8000, enter the API key (`local-dev-key` locally) and drop in a text file. The page shows processing status and a chart of the most frequent words.

## Run tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
```

## Deploy to AWS

Prerequisites: AWS CLI v2 configured (`aws configure`), Docker running, and a Bash shell (Git Bash or WSL on Windows).

> **Cost warning:** the load balancer, RDS, Fargate tasks and public IPs are billed while they exist. Set up an AWS Budget alert and destroy the stack when you finish.

```bash
bash scripts/deploy.sh you@example.com   # email is optional
```

Then confirm the SNS subscription email, and call the API:

```bash
API_URL=<ApiUrl from the output>
API_KEY=$(aws secretsmanager get-secret-value --secret-id <ApiKeySecretArn> \
  --query SecretString --output text --region ap-south-1)
curl -H "x-api-key: $API_KEY" -F "file=@sample.txt" $API_URL/documents
```

Remove everything:

```bash
bash scripts/destroy.sh
```

## API reference

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/health` | No | API and database health |
| POST | `/documents` | API key | Upload a file (max 1 MB) |
| GET | `/documents` | API key | List recent documents |
| GET | `/documents/{id}` | API key | Status and results |

## Limitations and future work

- CloudFront provides HTTPS to users, but CloudFront to load balancer is HTTP and the load balancer is still publicly reachable. Add a certificate and restrict the origin before sending real data.
- ECS tasks use public subnets to avoid NAT Gateway cost; inbound traffic is restricted by security groups.
- Add Cognito authentication, database migrations (Alembic) and OCR for scanned PDFs.

## Author

**Bhagyashree Mali**, B.E. Artificial Intelligence & Machine Learning

## License

[MIT](LICENSE)
