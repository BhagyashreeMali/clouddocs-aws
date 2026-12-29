import json
import os

import boto3


def handler(event, context):
    """Store every SNS notification in DynamoDB as an audit record."""
    table = boto3.resource("dynamodb").Table(os.environ["DYNAMODB_TABLE"])
    for record in event["Records"]:
        sns = record["Sns"]
        try:
            message = json.loads(sns["Message"])
        except ValueError:
            message = {"raw": sns["Message"]}
        table.put_item(Item={
            "event_id": sns["MessageId"],
            "timestamp": sns["Timestamp"],
            "message": json.dumps(message),
        })
