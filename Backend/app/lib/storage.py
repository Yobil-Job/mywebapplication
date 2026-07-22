import os
from fastapi import UploadFile
from app.config import get_settings

settings = get_settings()


async def save_upload(project_id: str, doc_type: str, file: UploadFile) -> tuple[str, int]:
    original_name = file.filename or "file"
    ext = original_name.rsplit(".", 1)[-1].lower() if "." in original_name else "bin"

    project_dir = os.path.join(settings.UPLOAD_DIR, project_id)
    os.makedirs(project_dir, exist_ok=True)

    filename = f"{doc_type}.{ext}"
    file_path = os.path.join(project_dir, filename)

    content = await file.read()
    file_size = len(content)

    with open(file_path, "wb") as f:
        f.write(content)

    file_url = f"{settings.UPLOAD_DIR}/{project_id}/{filename}"
    return file_url, file_size


def delete_file(file_url: str) -> None:
    if os.path.exists(file_url):
        os.remove(file_url)
