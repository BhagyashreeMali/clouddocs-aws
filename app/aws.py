from functools import lru_cache

import boto3

from app import config


@lru_cache
def client(service: str):
    # boto3 reads AWS_ENDPOINT_URL automatically, which is used for local development
    return boto3.client(service, region_name=config.AWS_REGION)
