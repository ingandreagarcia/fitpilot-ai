"""Packaged exercise catalog loader, multimedia validator, and S3 presigned URL generator."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

try:
    import boto3
    from botocore.config import Config
except ImportError:  # pragma: no cover - local test environments without boto3
    boto3 = None  # type: ignore[assignment]
    Config = None  # type: ignore[assignment]

DEFAULT_CATALOG_PATH = Path(__file__).resolve().parent.parent / "catalog" / "exercises.json"
PRESIGNED_TTL_SECONDS = 3600


def is_valid_youtube_url(url: Any) -> bool:
    """Validate that video_url is a well-formed YouTube HTTPS URL."""
    if not isinstance(url, str) or not url.startswith("https://"):
        return False
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return host in {"www.youtube.com", "youtube.com", "m.youtube.com", "youtu.be"} and bool(
        parsed.path and parsed.path != "/"
    )


def has_valid_multimedia(exercise: dict[str, Any]) -> bool:
    """Verify catalog item is active and has both S3 image key and YouTube video URL."""
    if exercise.get("activo") is not True:
        return False
    imagen_key = exercise.get("imagen_key")
    if not isinstance(imagen_key, str) or not imagen_key.startswith("catalog/images/"):
        return False
    return is_valid_youtube_url(exercise.get("video_url"))


def load_catalog(catalog_path: Path | None = None) -> list[dict[str, Any]]:
    """Load packaged catalog and filter out exercises without valid multimedia."""
    path = catalog_path or DEFAULT_CATALOG_PATH
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("El catálogo de ejercicios debe ser una lista JSON.")
    return [ex for ex in raw if isinstance(ex, dict) and has_valid_multimedia(ex)]


def generate_presigned_image_url(
    imagen_key: str,
    s3_client: Any = None,
    bucket_name: str | None = None,
    expires_in: int = PRESIGNED_TTL_SECONDS,
) -> str:
    """Generate a 3600s S3 presigned GET URL for a catalog image key."""
    bucket = bucket_name if bucket_name is not None else os.environ.get("S3_BUCKET_NAME", "")
    region = os.environ.get("AWS_REGION_NAME", os.environ.get("AWS_REGION", "us-east-2"))

    if s3_client is None and bucket and boto3 is not None:
        client_kwargs: dict[str, Any] = {
            "region_name": region,
            "endpoint_url": f"https://s3.{region}.amazonaws.com",
        }
        if Config is not None:
            client_kwargs["config"] = Config(signature_version="s3v4")
        s3_client = boto3.client("s3", **client_kwargs)

    if s3_client is not None and bucket:
        return str(
            s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket, "Key": imagen_key},
                ExpiresIn=expires_in,
            )
        )

    # Local/dev fallback URL when S3 bucket is not configured
    return f"https://example.invalid/{imagen_key}?expires_in={expires_in}"
