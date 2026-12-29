import json
import logging
import re
from collections import Counter

from app import config
from app.aws import client
from app.db import Document, Session, init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("worker")

STOP_WORDS = set("a an and are as at be by for from in is it of on or that the this to was with".split())


def analyze(content: str) -> tuple[int, list]:
    words = re.findall(r"[^\W\d_]+", content.lower())
    common = Counter(w for w in words if w not in STOP_WORDS and len(w) > 1)
    return len(words), [[word, count] for word, count in common.most_common(8)]


def detect_sentiment(content: str) -> str | None:
    """Amazon Comprehend sentiment (English). A failure never blocks processing."""
    text = content.encode()[:4500].decode(errors="ignore").strip()
    if not config.COMPREHEND_ENABLED or not text:
        return None
    try:
        return client("comprehend").detect_sentiment(Text=text, LanguageCode="en")["Sentiment"]
    except Exception:
        log.warning("Sentiment detection failed", exc_info=True)
        return None


def process(document_id: str):
    with Session.begin() as session:
        doc = session.get(Document, document_id)
        if not doc:
            log.warning("Document %s not found", document_id)
            return
        obj = client("s3").get_object(Bucket=config.S3_BUCKET, Key=doc.s3_key)
        content = obj["Body"].read().decode("utf-8", errors="ignore")
        doc.word_count, doc.top_words = analyze(content)
        doc.sentiment = detect_sentiment(content)
        doc.status = "COMPLETED"
    client("sns").publish(
        TopicArn=config.SNS_TOPIC_ARN,
        Message=json.dumps({"document_id": document_id, "status": "COMPLETED"}),
    )
    log.info("Processed %s", document_id)


def poll_once():
    response = client("sqs").receive_message(
        QueueUrl=config.SQS_QUEUE_URL, MaxNumberOfMessages=5, WaitTimeSeconds=20
    )
    for message in response.get("Messages", []):
        try:
            process(json.loads(message["Body"])["document_id"])
        except Exception:
            # Left on the queue: SQS retries, then moves it to the dead-letter queue
            log.exception("Processing failed")
            continue
        client("sqs").delete_message(
            QueueUrl=config.SQS_QUEUE_URL, ReceiptHandle=message["ReceiptHandle"]
        )


if __name__ == "__main__":
    init_db()
    log.info("Worker started")
    while True:
        poll_once()
