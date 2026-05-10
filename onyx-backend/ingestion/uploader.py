"""
Handles saving uploaded files to disk under UPLOADS_DIR/{project_id}/
and computing their SHA-256 hash for duplicate detection.
"""

import hashlib
import shutil
from pathlib import Path

from config import UPLOADS_DIR

def save_upload(project_id: str, filename: str, file_bytes: bytes) -> tuple[str, str]:
    """
    Save file_bytes to UPLOADS_DIR/{project_id}/{filename}.
    Returns (saved_path_str, sha256_hex).
    """
    dest_dir = Path(UPLOADS_DIR) / project_id
    dest_dir.mkdir(parents=True, exist_ok=True)

    dest_path = dest_dir / filename
    dest_path.write_bytes(file_bytes)
    print(f"INFO: Saved upload: {dest_path}")

    sha256 = hashlib.sha256(file_bytes).hexdigest()
    return str(dest_path), sha256

def delete_upload(source_path: str) -> bool:
    """Delete a previously uploaded file from disk. Returns True if deleted."""
    p = Path(source_path)
    if p.exists():
        p.unlink()
        print(f"INFO: Deleted file from disk: {source_path}")
        try:
            p.parent.rmdir()
        except OSError:
            pass
        return True
    print(f"WARNING: File not found on disk for deletion: {source_path}")
    return False
