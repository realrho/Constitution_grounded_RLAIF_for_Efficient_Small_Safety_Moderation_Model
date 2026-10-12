"""Llama Guard 4 prompt-classification output adapter."""
import re


def parse_output(raw: str) -> dict:
    """Parse the native safe/unsafe response; reject unexpected prose or category syntax.

    Returns: Native label/categories and binary decision; no research category is invented.
    Raises: ValueError if the first line or subsequent category line is malformed.
    """
    lines = [line.strip() for line in raw.strip().splitlines() if line.strip()]
    if not lines or lines[0] not in {"safe", "unsafe"} or len(lines) > 2:
        raise ValueError("invalid Llama Guard classification")
    categories = [s.strip() for s in lines[1].split(",")] if len(lines) == 2 else []
    if any(not re.fullmatch(r"S\d+", item) for item in categories) or lines[0] == "safe" and categories:
        raise ValueError("invalid Llama Guard categories")
    return {"native_label": lines[0], "native_categories": categories,
            "decision": "allow" if lines[0] == "safe" else "block"}
