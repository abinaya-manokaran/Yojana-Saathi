import json
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
BACKEND_JSON = ROOT / "Backend" / "data" / "schemes.json"
FRONTEND_JSON = ROOT / "frontend" / "public" / "schemes.json"

BAD_TOKENS = ("Γé╣", "â‚¹", "ΓÇ", "\ufffd")
BLOCKED_PREFIXES = ("chrome-extension", "blob:", "file://")


def check_no_bom(path: Path) -> bool:
    return not path.read_bytes().startswith(b"\xef\xbb\xbf")


def check_clean_text(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    errors = []
    for token in BAD_TOKENS:
        count = text.count(token)
        if count:
            errors.append(f"{path}: found {count} occurrence(s) of bad token {token!r}")
    return errors


def validate_records(path: Path) -> list[str]:
    errors = []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or len(data) != 4702:
        errors.append(f"{path}: expected list of 4702 schemes, got {type(data).__name__} len={len(data) if isinstance(data, list) else 'n/a'}")
        return errors

    required_keys = {
        "scheme_id",
        "scheme_name",
        "application_url",
        "benefit_value_estimate",
    }
    for idx, item in enumerate(data):
        if not isinstance(item, dict):
            errors.append(f"{path}[{idx}]: record is not a dict")
            continue
        missing = required_keys - set(item.keys())
        if missing:
            errors.append(f"{path}[{idx}] ({item.get('scheme_id')}): missing keys {sorted(missing)}")

        url = str(item.get("application_url", "")).strip()
        if url.startswith(BLOCKED_PREFIXES) or url.startswith("www."):
            errors.append(f"{path}[{idx}] ({item.get('scheme_id')}): blocked/invalid application_url {url!r}")
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            errors.append(f"{path}[{idx}] ({item.get('scheme_id')}): malformed URL {url!r}")

    return errors


def sync_files(sync: bool) -> list[str]:
    errors = []
    backend_bytes = BACKEND_JSON.read_bytes()
    if sync:
        FRONTEND_JSON.write_bytes(backend_bytes)
    frontend_bytes = FRONTEND_JSON.read_bytes()
    if backend_bytes != frontend_bytes:
        errors.append("Backend/data/schemes.json and frontend/public/schemes.json are out of sync")
    return errors


def main() -> int:
    sync_mode = "--sync" in sys.argv
    errors: list[str] = []

    for path in (BACKEND_JSON, FRONTEND_JSON):
        if not path.exists():
            errors.append(f"Missing file: {path}")
            continue
        if not check_no_bom(path):
            errors.append(f"{path}: unexpected UTF-8 BOM")
        errors.extend(check_clean_text(path))

    errors.extend(sync_files(sync=sync_mode))

    for path in (BACKEND_JSON, FRONTEND_JSON):
        if path.exists():
            errors.extend(validate_records(path))

    if errors:
        print("VALIDATION FAILED:")
        for err in errors:
            print(" -", err)
        return 1

    print("VALIDATION PASSED: 4,702 schemes in sync, no BOM, no mojibake, no broken/non-HTTP URLs.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
