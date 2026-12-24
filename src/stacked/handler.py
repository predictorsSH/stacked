import logging
import os

import anthropic
import boto3
from anthropic import WorkloadIdentityCredentials

from stacked.run import run_daily
from stacked.storage import S3Storage

s3_client = boto3.client("s3")

logger = logging.getLogger(__name__)

logging.getLogger().setLevel(logging.INFO)


def get_aws_identity_token() -> str:
    response = boto3.client("sts").get_web_identity_token(
        Audience=["https://api.anthropic.com"],
        SigningAlgorithm="RS256",
        DurationSeconds=300,
    )
    return response["WebIdentityToken"]


def handler(event, context):

    client = anthropic.Anthropic(
        credentials=WorkloadIdentityCredentials(
            identity_token_provider=get_aws_identity_token,
            federation_rule_id=os.environ["ANTHROPIC_FEDERATION_RULE_ID"],
            organization_id=os.environ["ANTHROPIC_ORGANIZATION_ID"],
            service_account_id=os.environ["ANTHROPIC_SERVICE_ACCOUNT_ID"],
        )
    )

    storage = S3Storage(s3_client, prefix="digests/", bucket=os.environ["DIGEST_BUCKET"])
    key = run_daily(None, client=client, storage=storage)
    logger.info("저장 완료: %s", key)
    return {"key": key}
