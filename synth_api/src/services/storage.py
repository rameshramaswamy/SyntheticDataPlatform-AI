import boto3
from botocore.config import Config
from synth_api.config.settings import api_settings

class StorageService:
    def __init__(self):
        # OPTIMIZATION: Config signature version for Presigned URLs
        self.s3_client = boto3.client(
            's3',
            endpoint_url=api_settings.MINIO_ENDPOINT, # Ensure this is accessible to the USER (public URL)
            aws_access_key_id=api_settings.MINIO_ACCESS_KEY,
            aws_secret_access_key=api_settings.MINIO_SECRET_KEY,
            config=Config(signature_version='s3v4'),
            region_name="us-east-1"
        )

    def generate_download_url(self, s3_key: str, expiration=3600) -> str:
        """
        Generates a temporary URL. User downloads directly from Object Store.
        API Server RAM usage = 0 bytes.
        """
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': api_settings.MINIO_BUCKET,
                    'Key': s3_key
                },
                ExpiresIn=expiration
            )
            return url
        except Exception as e:
            print(f"Failed to generate URL: {e}")
            return None