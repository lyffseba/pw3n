"""Exact, unique, non-overlapping edits. Same contract as the PINGI `edit` tool."""

from __future__ import annotations


def apply_pi_edits(original: str, edits: list[dict[str, str]]) -> tuple[str | None, str | None]:
    if not isinstance(edits, list) or len(edits) == 0:
        return None, "Error: `edits` must be a non-empty list of {oldText, newText} objects."

    spans: list[tuple[int, int, str, int]] = []
    for idx, item in enumerate(edits):
        if not isinstance(item, dict) or "oldText" not in item or "newText" not in item:
            return None, f"Error: edits[{idx}] must contain both 'oldText' and 'newText'."
        old_text = item["oldText"]
        new_text = item["newText"]
        if not isinstance(old_text, str) or not isinstance(new_text, str):
            return None, f"Error: edits[{idx}].oldText and newText must be strings."
        if old_text == "":
            return None, f"Error: edits[{idx}].oldText cannot be empty."
        first = original.find(old_text)
        if first == -1:
            return None, f"Error: edits[{idx}].oldText not found in file."
        if original.find(old_text, first + 1) != -1:
            return None, f"Error: edits[{idx}].oldText matched multiple locations in file."
        spans.append((first, first + len(old_text), new_text, idx))

    spans.sort(key=lambda span: span[0])
    for i in range(1, len(spans)):
        _, prev_end, _, prev_idx = spans[i - 1]
        cur_start, _, _, cur_idx = spans[i]
        if cur_start < prev_end:
            return None, f"Error: edits[{prev_idx}] and edits[{cur_idx}] overlap in the original file."

    parts: list[str] = []
    cursor = 0
    for start, end, new_text, _ in spans:
        parts.append(original[cursor:start])
        parts.append(new_text)
        cursor = end
    parts.append(original[cursor:])
    return "".join(parts), None
