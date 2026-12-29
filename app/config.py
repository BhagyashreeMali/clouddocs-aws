import os

from sqlalchemy.engine import URL

AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
S3_BUCKET = os.getenv("S3_BUCKET", "clouddocs-local")
SQS_QUEUE_URL = os.getenv("SQS_QUEUE_URL", "")
SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "")
DYNAMODB_TABLE = os.getenv("DYNAMODB_TABLE", "clouddocs-activity")
API_KEY = os.getenv("API_KEY", "")
COMPREHEND_ENABLED = os.getenv("COMPREHEND_ENABLED") == "true"
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "")
TEXTRACT_ENABLED = os.getenv("TEXTRACT_ENABLED") == "true"
MAX_UPLOAD_BYTES = 1_000_000


def database_url():
    if os.getenv("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    return URL.create(
        "postgresql+psycopg",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "clouddocs"),
    )
