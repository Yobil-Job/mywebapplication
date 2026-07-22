import hashlib
import time
import httpx
from app.config import get_settings

settings = get_settings()

CLOUDINARY_BASE = "https://api.cloudinary.com/v1_1"


def _sign_upload(params: dict) -> str:
    sorted_str = "&".join(f"{k}={params[k]}" for k in sorted(params.keys()))
    to_sign = f"{sorted_str}{settings.CLOUDINARY_API_SECRET}"
    return hashlib.sha1(to_sign.encode()).hexdigest()


async def upload_to_cloudinary(
    file_bytes: bytes,
    filename: str,
    folder: str = "sitesense",
    resource_type: str = "auto",
) -> dict:
    timestamp = str(int(time.time()))

    params_to_sign = {
        "folder": folder,
        "timestamp": timestamp,
    }
    signature = _sign_upload(params_to_sign)

    url = f"{CLOUDINARY_BASE}/{settings.CLOUDINARY_CLOUD_NAME}/{resource_type}/upload"

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            url,
            data={
                "api_key": settings.CLOUDINARY_API_KEY,
                "timestamp": timestamp,
                "signature": signature,
                "folder": folder,
            },
            files={"file": (filename, file_bytes, "application/octet-stream")},
        )

    if response.status_code != 200:
        raise Exception(f"Cloudinary upload failed: {response.status_code} - {response.text}")

    data = response.json()
    return {
        "url": data["secure_url"],
        "public_id": data["public_id"],
        "format": data.get("format", ""),
        "width": data.get("width", 0),
        "height": data.get("height", 0),
        "bytes": data.get("bytes", 0),
    }


async def delete_from_cloudinary(public_id: str) -> bool:
    if not public_id:
        return False

    timestamp = str(int(time.time()))
    params_to_sign = {
        "public_id": public_id,
        "timestamp": timestamp,
    }
    signature = _sign_upload(params_to_sign)

    url = f"{CLOUDINARY_BASE}/{settings.CLOUDINARY_CLOUD_NAME}/image/destroy"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            url,
            data={
                "api_key": settings.CLOUDINARY_API_KEY,
                "public_id": public_id,
                "timestamp": timestamp,
                "signature": signature,
            },
        )

    return response.status_code == 200
