"""Payment screenshots live on disk, not in the database.

Each upload is written to `PAYMENT_PROOF_DIR` (default `backend/var/payment_proofs`)
under a random filename; the booking row keeps that filename and content type.
Reads come back to the browser as base64 data URLs, so the folder is never
mounted as public static files and only the booking's owner or an admin can
fetch a screenshot.
"""

from __future__ import annotations

import logging
import re
import uuid
from pathlib import Path

from app.core.config import get_settings
from app.core.errors import BadRequestError

logger = logging.getLogger(__name__)

MAX_PAYMENT_PROOF_BYTES = 5 * 1024 * 1024

EXTENSIONS = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}

# Only names this module generated are ever read or deleted.
STORED_NAME = re.compile(r"^[0-9a-f]{32}\.(png|jpg|webp)$")


def _sniff(data: bytes) -> str | None:
    """Trust the bytes, not the browser-supplied content type."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _directory() -> Path:
    directory = get_settings().payment_proof_dir
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def save_payment_proof(data: bytes) -> tuple[str, str]:
    """Validate and store one screenshot; returns (filename, content_type)."""
    if not data:
        raise BadRequestError(
            "Choose the screenshot of your payment.",
            code="PAYMENT_PROOF_EMPTY",
            fields=[{"field": "file", "message": "The uploaded file is empty."}],
        )
    if len(data) > MAX_PAYMENT_PROOF_BYTES:
        raise BadRequestError(
            "The screenshot must be 5 MB or smaller.",
            code="PAYMENT_PROOF_TOO_LARGE",
            fields=[{"field": "file", "message": "The screenshot must be 5 MB or smaller."}],
        )
    content_type = _sniff(data)
    if content_type is None:
        raise BadRequestError(
            "Upload a PNG, JPG or WebP screenshot.",
            code="PAYMENT_PROOF_TYPE_INVALID",
            fields=[{"field": "file", "message": "Only PNG, JPG or WebP images are accepted."}],
        )

    filename = f"{uuid.uuid4().hex}{EXTENSIONS[content_type]}"
    (_directory() / filename).write_bytes(data)
    return filename, content_type


def load_payment_proof(filename: str) -> bytes | None:
    if not STORED_NAME.fullmatch(filename):
        return None
    try:
        return (_directory() / filename).read_bytes()
    except FileNotFoundError:
        return None


def delete_payment_proof(filename: str) -> None:
    if not STORED_NAME.fullmatch(filename):
        return
    try:
        (_directory() / filename).unlink()
    except FileNotFoundError:
        return
    except OSError:
        logger.warning("could not delete payment proof %s", filename)
