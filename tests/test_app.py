import os

os.environ.update(
    DATABASE_URL="sqlite:///./test.db",
    API_KEY="test-key",
    AWS_REGION="ap-south-1",
    AWS_ACCESS_KEY_ID="test",
    AWS_SECRET_ACCESS_KEY="test",
)
os.environ.pop("AWS_ENDPOINT_URL", None)

from fastapi.testclient import TestClient  # noqa: E402
from moto import mock_aws  # noqa: E402

from app import config, worker  # noqa: E402
from app.aws import client  # noqa: E402
from app.main import app  # noqa: E402

HEADERS = {"x-api-key": "test-key"}


def test_analyze():
    count, top = worker.analyze("Cloud cloud computing is the future")
    assert count == 6
    assert top[0] == ["cloud", 2]


def test_dashboard_loads():
    with TestClient(app) as api:
        assert "CloudDocs" in api.get("/").text


def test_sentiment(monkeypatch):
    class Fake:
        def detect_sentiment(self, **_):
            return {"Sentiment": "POSITIVE"}

    monkeypatch.setattr(config, "COMPREHEND_ENABLED", True)
    monkeypatch.setattr(worker, "client", lambda _: Fake())
    assert worker.detect_sentiment("great work") == "POSITIVE"


def test_summary_and_text_extraction():
    assert worker.extract_text("a.txt", b"hello") == "hello"
    summary = worker.summarize("Cloud is useful. Cats sleep. Cloud scales cloud apps. Rain fell.")
    assert "Cloud scales cloud apps." in summary


def test_image_text_uses_textract(monkeypatch):
    class Fake:
        def detect_document_text(self, **_):
            return {"Blocks": [{"BlockType": "LINE", "Text": "hello cloud"}]}

    monkeypatch.setattr(config, "TEXTRACT_ENABLED", True)
    monkeypatch.setattr(worker, "client", lambda _: Fake())
    assert worker.extract_text("scan.png", b"x") == "hello cloud"


def test_requires_api_key():
    with TestClient(app) as api:
        assert api.get("/documents").status_code == 401


@mock_aws
def test_upload_and_process():
    client.cache_clear()
    client("s3").create_bucket(
        Bucket=config.S3_BUCKET,
        CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
    )
    config.SQS_QUEUE_URL = client("sqs").create_queue(QueueName="q")["QueueUrl"]
    config.SNS_TOPIC_ARN = client("sns").create_topic(Name="t")["TopicArn"]

    with TestClient(app) as api:
        response = api.post("/documents", headers=HEADERS, files={"file": ("a.txt", b"aws aws python")})
        assert response.status_code == 202
        worker.poll_once()
        result = api.get(f"/documents/{response.json()['id']}", headers=HEADERS).json()

    assert result["status"] == "COMPLETED"
    assert result["word_count"] == 3
    assert result["top_words"][0] == "aws"
