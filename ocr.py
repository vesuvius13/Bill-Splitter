"""Bill OCR via a local VLM served by Ollama.

Default model: qwen2.5vl:7b  (pull once with `ollama pull qwen2.5vl:7b`).
Lighter option: qwen2.5vl:3b  or  minicpm-v:8b
"""
from __future__ import annotations

import base64
import json
import re
from pathlib import Path

import ollama

DEFAULT_MODEL = "qwen2.5vl:7b"

PROMPT = """You are a precise receipt parser. Look at the bill image and extract every line item.

Return ONLY a JSON object with this exact shape, no prose, no markdown fences:
{
  "items": [
    {"name": "<item name as printed>", "qty": <int, default 1>, "unit_price": <float, per-unit price>, "category": "food" | "drink"}
  ],
  "taxes_and_charges": <float, sum of ALL taxes (GST/CGST/SGST/VAT), service charges, and tips visible on the bill; 0 if none>,
  "total": <float or null, grand total on the bill>,
  "currency": "<symbol or code if visible, else null>"
}

Rules:
- unit_price is the per-unit price (the "Price" column). Do NOT multiply by qty.
- Classify as "drink" for any beverage (beer, wine, cocktails, spirits, juice, soda, tea, coffee, water, etc). Everything else is "food".
- Items listed under a "Bar" or "Beverage" section are always "drink".
- Do not include subtotal/tax/discount/total rows in items.
- Include add-on rows (e.g. extra bread) as separate items.
- taxes_and_charges: ADD UP every tax line (CGST, SGST, IGST, VAT, GST, service charge, tip). Subtract any round-off.
- Output strictly valid JSON, no markdown.
"""


def _b64(image_path: str | Path) -> str:
    return base64.b64encode(Path(image_path).read_bytes()).decode()


def _extract_json(text: str) -> dict:
    # tolerate stray markdown fences or leading prose
    fence = re.search(r"\{.*\}", text, re.DOTALL)
    if not fence:
        raise ValueError(f"No JSON object in model output:\n{text[:500]}")
    return json.loads(fence.group(0))


def parse_bill(image_path: str | Path, model: str = DEFAULT_MODEL) -> dict:
    resp = ollama.chat(
        model=model,
        messages=[{"role": "user", "content": PROMPT, "images": [_b64(image_path)]}],
        options={"temperature": 0.0},
    )
    return _extract_json(resp["message"]["content"])
