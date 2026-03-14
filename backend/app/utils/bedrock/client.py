"""Bedrock Runtime client wrapper."""

import logging
from typing import Optional

import boto3
from botocore.config import Config

from ...config import config

logger = logging.getLogger(__name__)

# Extended timeout for Nova (60 min max)
BEDROCK_READ_TIMEOUT = 3600
BEDROCK_CONNECT_TIMEOUT = 60

_client: Optional[object] = None


def get_bedrock_runtime_client():
    """Get or create Bedrock Runtime client."""
    global _client
    if _client is None:
        _client = boto3.client(
            "bedrock-runtime",
            region_name=config.BEDROCK_REGION,
            config=Config(
                connect_timeout=BEDROCK_CONNECT_TIMEOUT,
                read_timeout=BEDROCK_READ_TIMEOUT,
                retries={"max_attempts": 1, "mode": "standard"},
            ),
        )
    return _client
