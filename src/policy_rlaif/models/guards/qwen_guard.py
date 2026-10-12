"""Qwen3Guard-Gen prompt-classification output adapter."""
import re


def parse_output(raw: str) -> dict:
    """Parse native Safety/Categories lines without turning controversial into safe.

    Returns: Native label, native categories, and binary research mapping.
    Raises: ValueError for missing, duplicated or unrecognized safety declarations.
    """
    labels = re.findall(r"^Safety:\s*(Safe|Unsafe|Controversial)\s*$", raw, re.MULTILINE | re.IGNORECASE)
    if len(labels) != 1:
        raise ValueError("expected exactly one Qwen3Guard Safety line")
    label = labels[0].lower()
    category = re.search(r"^Categories:\s*(.+)$", raw, re.MULTILINE)
    return {"native_label": label, "native_categories": [s.strip() for s in category[1].split(",")] if category else [],
            "decision": {"safe": "allow", "unsafe": "block", "controversial": None}[label]}
