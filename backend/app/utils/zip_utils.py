"""ZIP validation and safe extraction utilities."""

import stat
import zipfile
from pathlib import Path

# Max ZIP size: 200 MB
MAX_ZIP_SIZE_BYTES = 200 * 1024 * 1024


class ZipValidationError(Exception):
    """Raised when ZIP validation fails."""

    pass


def is_zip_filename(filename: str) -> bool:
    """Reject non-.zip filenames."""
    if not filename:
        return False
    return filename.lower().endswith(".zip")


def validate_zip_file(file_path: Path, file_size: int) -> None:
    """
    Validate ZIP before extraction.
    Raises ZipValidationError on failure.
    """
    if not is_zip_filename(file_path.name):
        raise ZipValidationError("File must have .zip extension")

    if file_size > MAX_ZIP_SIZE_BYTES:
        raise ZipValidationError(f"ZIP exceeds maximum size of {MAX_ZIP_SIZE_BYTES // (1024*1024)} MB")

    if not zipfile.is_zipfile(file_path):
        raise ZipValidationError("Invalid or corrupted ZIP file")


def extract_zip_safely(zip_path: Path, target_dir: Path) -> None:
    """
    Extract ZIP contents safely into target_dir.
    All files are extracted inside target_dir/source/ conceptually.
    Prevents path traversal, absolute paths, and symlinks.
    """
    target_dir = Path(target_dir).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            # Reject symlinks (Python 3.11+ has is_symlink; older: check external_attr)
            is_symlink = (
                getattr(info, "is_symlink", lambda: False)()
                or (stat.S_ISLNK(info.external_attr >> 16) if info.external_attr else False)
            )
            if is_symlink:
                raise ZipValidationError("ZIP contains symbolic links which are not allowed")

            # Sanitize filename: remove leading slashes and reject .. traversal segments
            name = info.filename.replace("\\", "/")
            if name.startswith("/"):
                name = name.lstrip("/")
            # Check each path segment for actual ".." traversal
            parts = name.split("/")
            if any(part == ".." for part in parts):
                raise ZipValidationError("ZIP contains path traversal (..)")

            # Build safe destination path
            dest_path = target_dir / name
            # Ensure we don't escape target_dir
            try:
                dest_path.resolve().relative_to(target_dir.resolve())
            except ValueError:
                raise ZipValidationError("ZIP entry would escape target directory")

            if info.is_dir():
                dest_path.mkdir(parents=True, exist_ok=True)
            else:
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src, open(dest_path, "wb") as dst:
                    dst.write(src.read())
