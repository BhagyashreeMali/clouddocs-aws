import json
import secrets
import uuid
from contextlib import asynccontextmanager
from pathlib import Path, PurePath

from fastapi import Depends, FastAPI, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select, text

from app import config
from app.aws import client
from app.db import Document, Session, init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="CloudDocs API", version="1.0.0", lifespan=lifespan)


def require_api_key(x_api_key: str = Header(default="")):
    if not config.API_KEY or not secrets.compare_digest(x_api_key.encode(), config.API_KEY.encode()):
        raise HTTPException(401, "Invalid or missing API key")


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


def serialize(doc: Document) -> dict:
    return {
        "id": doc.id,
        "filename": doc.filename,
        "status": doc.status,
        "word_count": doc.word_count,
        "sentiment": doc.sentiment,
        "summary": doc.summary,
        "top_words": [w for w, _ in doc.top_words] if doc.top_words else None,
        "word_frequencies": doc.top_words,
        "created_at": doc.created_at.isoformat(),
    }


@app.get("/health")
def health():
    with Session() as session:
        session.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.post("/documents", status_code=202, dependencies=[Depends(require_api_key)])
def upload(file: UploadFile):
    body = file.file.read(config.MAX_UPLOAD_BYTES + 1)
    if not body:
        raise HTTPException(400, "File is empty")
    if len(body) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File is larger than 1 MB")

    doc_id = str(uuid.uuid4())
    name = PurePath(file.filename or "file.txt").name[-200:]
    key = f"uploads/{doc_id}/{name}"

    client("s3").put_object(Bucket=config.S3_BUCKET, Key=key, Body=body)
    with Session.begin() as session:
        doc = Document(id=doc_id, filename=name, s3_key=key)
        session.add(doc)
    client("sqs").send_message(
        QueueUrl=config.SQS_QUEUE_URL, MessageBody=json.dumps({"document_id": doc_id})
    )
    return serialize(doc)


@app.get("/documents", dependencies=[Depends(require_api_key)])
def list_documents(limit: int = 20):
    with Session() as session:
        query = select(Document).order_by(Document.created_at.desc()).limit(max(1, min(limit, 100)))
        return [serialize(d) for d in session.scalars(query)]


@app.get("/documents/{doc_id}", dependencies=[Depends(require_api_key)])
def get_document(doc_id: str):
    with Session() as session:
        doc = session.get(Document, doc_id)
        if not doc:
            raise HTTPException(404, "Document not found")
        return serialize(doc)
