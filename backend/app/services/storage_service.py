"""Secure image upload service supporting Cloudinary primary storage and local /uploads fallback."""
import hashlib
import time
import uuid
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import urlparse

import requests
from fastapi import HTTPException, UploadFile, status
from PIL import Image
import io

from app.config import get_settings

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB


def _parse_cloudinary_creds(settings) -> Optional[Tuple[str, str, str]]:
    if settings.CLOUDINARY_CLOUD_NAME and settings.CLOUDINARY_API_KEY and settings.CLOUDINARY_API_SECRET:
        return (
            settings.CLOUDINARY_CLOUD_NAME,
            settings.CLOUDINARY_API_KEY,
            settings.CLOUDINARY_API_SECRET,
        )
    if settings.CLOUDINARY_URL:
        # Format: cloudinary://api_key:api_secret@cloud_name
        parsed = urlparse(settings.CLOUDINARY_URL)
        if parsed.scheme == "cloudinary" and parsed.username and parsed.password and parsed.hostname:
            return (parsed.hostname, parsed.username, parsed.password)
    return None


def _validate_image_bytes(content: bytes, filename: str) -> str:
    if len(content) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image exceeds the 5 MB upload size limit.",
        )

    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only JPG, JPEG, PNG, and WEBP images are allowed.",
        )

    try:
        with Image.open(io.BytesIO(content)) as img:
            img.verify()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted image file.",
        )
    return ext


def upload_image(file: UploadFile, subfolder: str = "products") -> dict:
    """Validate and store an uploaded image to Cloudinary (if configured) or local /uploads."""
    settings = get_settings()
    content = file.file.read()
    ext = _validate_image_bytes(content, file.filename or "image.jpg")

    creds = _parse_cloudinary_creds(settings)
    if creds:
        cloud_name, api_key, api_secret = creds
        timestamp = int(time.time())
        folder = f"{settings.CLOUDINARY_FOLDER}/{subfolder}".strip("/")
        public_id = f"{subfolder}_{uuid.uuid4().hex[:12]}"
        params_to_sign = f"folder={folder}&public_id={public_id}&timestamp={timestamp}{api_secret}"
        signature = hashlib.sha1(params_to_sign.encode("utf-8")).hexdigest()

        upload_url = f"https://api.cloudinary.com/v1_1/{cloud_name}/image/upload"
        resp = requests.post(
            upload_url,
            data={
                "api_key": api_key,
                "timestamp": str(timestamp),
                "folder": folder,
                "public_id": public_id,
                "signature": signature,
            },
            files={"file": (file.filename or f"upload{ext}", content, file.content_type or "image/jpeg")},
            timeout=30,
        )
        if resp.status_code >= 400:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Cloudinary upload failed: {resp.text}",
            )
        data = resp.json()
        return {
            "image_url": data["secure_url"],
            "public_id": data.get("public_id"),
            "storage": "cloudinary",
        }

    # Local fallback storage when Cloudinary credentials are not yet configured
    target_dir = settings.UPLOAD_DIR / subfolder
    target_dir.mkdir(parents=True, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}{ext}"
    file_path = target_dir / unique_name
    file_path.write_bytes(content)
    return {
        "image_url": f"/uploads/{subfolder}/{unique_name}",
        "public_id": None,
        "storage": "local",
    }
