
import os
from urllib.parse import quote

class LocalStorage:
    def __init__(self, upload_dir: str, base_url: str = "/uploads"):
        self.upload_dir = upload_dir
        self.base_url = base_url
        os.makedirs(self.upload_dir, exist_ok=True)

    def save_file(self, file_storage, key: str) -> str:
        dest_path = os.path.join(self.upload_dir, key)
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        file_storage.save(dest_path)
        return f"{self.base_url}/{quote(key)}"

    def delete_file(self, key: str):
        try:
            os.remove(os.path.join(self.upload_dir, key))
        except FileNotFoundError:
            pass

class S3Storage:
    def __init__(self, bucket: str, region: str, prefix: str = ""):
        import boto3
        self.bucket = bucket
        self.region = region
        self.prefix = prefix.strip("/")
        self.s3 = boto3.client("s3", region_name=region)

    def save_file(self, file_storage, key: str) -> str:
        path = f"{self.prefix}/{key}" if self.prefix else key
        self.s3.upload_fileobj(file_storage.stream, self.bucket, path, ExtraArgs={"ACL": "public-read"})
        return f"https://{self.bucket}.s3.{self.region}.amazonaws.com/{path}"

    def delete_file(self, key: str):
        path = f"{self.prefix}/{key}" if self.prefix else key
        self.s3.delete_object(Bucket=self.bucket, Key=path)
