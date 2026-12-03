import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from .config import settings


class S3Storage:
    """Private object storage (MinIO / S3). Documents never leave this bucket."""

    def __init__(self):
        self.bucket = settings.s3_bucket
        self.client = boto3.client(
            "s3", endpoint_url=settings.s3_endpoint,
            aws_access_key_id=settings.s3_access_key, aws_secret_access_key=settings.s3_secret_key,
            config=Config(signature_version="s3v4"), region_name="us-east-1",
        )

    def ensure_bucket(self):
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except ClientError:
            self.client.create_bucket(Bucket=self.bucket)

    def put(self, key: str, data: bytes):
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType="application/pdf")

    def get(self, key: str) -> bytes:
        return self.client.get_object(Bucket=self.bucket, Key=key)["Body"].read()


class MemoryStorage:
    def __init__(self):
        self.objects: dict[str, bytes] = {}

    def ensure_bucket(self):
        pass

    def put(self, key, data):
        self.objects[key] = data

    def get(self, key):
        return self.objects[key]


_storage = None


def get_storage():
    global _storage
    if _storage is None:
        _storage = S3Storage()
    return _storage
