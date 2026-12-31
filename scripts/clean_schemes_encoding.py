import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGETS = [
    ROOT / "Backend" / "data" / "schemes.json",
    ROOT / "frontend" / "public" / "schemes.json",
]

REPLACEMENTS = [
    ("Γé╣", "₹"),
    ("â‚¹", "₹"),
    ("â€”", "—"),
    ("â€“", "–"),
    ("â€™", "’"),
    ("â€œ", "“"),
    ("â€\x9d", "”"),
    ("ΓÇô", "–"),
    ("ΓÇö", "—"),
    ("ΓÇÖ", "’"),
    ("ΓÇ£", "“"),
    ("ΓÇ", ""),
    ("\ufffd", ""),
]


def clean_text(text: str) -> tuple[str, int]:
    count = 0
    for bad, good in REPLACEMENTS:
        occurrences = text.count(bad)
        if occurrences:
            text = text.replace(bad, good)
            count += occurrences
    # Collapse accidental double spaces left after stripping broken tokens
    cleaned = re.sub(r"[ \t]{2,}", " ", text)
    if cleaned != text:
        count += 1
    return cleaned, count


def clean_value(obj):
    if isinstance(obj, str):
        return clean_text(obj)
    if isinstance(obj, list):
        total = 0
        new_list = []
        for item in obj:
            val, c = clean_value(item)
            new_list.append(val)
            total += c
        return new_list, total
    if isinstance(obj, dict):
        total = 0
        new_dict = {}
        for k, v in obj.items():
            new_k, c1 = clean_value(k)
            new_v, c2 = clean_value(v)
            new_dict[new_k] = new_v
            total += c1 + c2
        return new_dict, total
    return obj, 0


def process_file(path: Path) -> None:
    if not path.exists():
        print(f"MISSING: {path}")
        return
    raw_bytes = path.read_bytes()
    had_bom = raw_bytes.startswith(b"\xef\xbb\xbf")
    text = raw_bytes.decode("utf-8-sig")
    data = json.loads(text)
    cleaned_data, fix_count = clean_value(data)

    # Write clean UTF-8 without BOM while keeping readable JSON formatting
    output_text = json.dumps(cleaned_data, ensure_ascii=False, indent=2) + "\n"
    path.write_bytes(output_text.encode("utf-8"))
    print(f"{path}: had_bom={had_bom}, fixes={fix_count}, records={len(cleaned_data) if isinstance(cleaned_data, list) else 'n/a'}")


def main() -> None:
    for target in TARGETS:
        process_file(target)


if __name__ == "__main__":
    main()