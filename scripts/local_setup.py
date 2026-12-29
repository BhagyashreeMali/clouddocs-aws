"""Create the mock AWS resources used by docker compose."""
import time

from app import config
from app.aws import client

for attempt in range(20):
    try:
        client("s3").list_buckets()["Buckets"] or client("s3").create_bucket(
            Bucket=config.S3_BUCKET,
            CreateBucketConfiguration={"LocationConstraint": config.AWS_REGION},
        )
        client("sqs").create_queue(QueueName="clouddocs-queue")
        client("sns").create_topic(Name="clouddocs-topic")
        print("Local AWS resources ready")
        break
    except Exception:
        if attempt == 19:
            raise
        time.sleep(2)
