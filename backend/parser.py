"""Парсер прайс-листа: schema.org JSON-LD Product."""
from __future__ import annotations

import json
import re

LD_JSON_RE = re.compile(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)


def clean_text(value, max_length: int) -> str:
    text = re.sub(r"<[^>]*>", " ", str(value or ""))
    text = text.replace("&amp;", "&").replace("&quot;", '"').replace("&nbsp;", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_length]


def parse_price(raw) -> float:
    text = re.sub(r"[^0-9.,]", "", str(raw or ""))
    if not text:
        return 0.0
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    else:
        text = text.replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return 0.0


def product_slug(name: str) -> str:
    slug = clean_text(name, 100).lower()
    slug = re.sub(r"[^a-zа-яё0-9]+", "-", slug).strip("-")
    return slug[:70] or "item"


def categorize_product(name: str, description: str) -> str:
    text = f"{name} {description}".lower()
    if re.search(r"ножнич|подъёмн|подъемн|lift", text):
        return "Ножничные тележки"
    if re.search(r"весов|scale|взвеш", text):
        return "Весовые тележки"
    if re.search(r"ролик|колес|колёс|ремкомплект|гидроузел|запчаст|манжет|насос", text):
        return "Запчасти"
    return "Гидравлические тележки"


def parse_product_html(html: str) -> list[dict]:
    found: dict[str, dict] = {}

    def visit(node):
        if isinstance(node, list):
            for child in node:
                visit(child)
            return
        if not isinstance(node, dict):
            return

        types = node.get("@type")
        types = types if isinstance(types, list) else [types]
        if any(str(t).lower() == "product" for t in types) and node.get("name"):
            offers = node.get("offers") or {}
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            price = parse_price(offers.get("price", offers.get("lowPrice", "")))
            name = clean_text(node.get("name"), 180)
            if name and price > 0:
                description = clean_text(node.get("description") or "Складская техника", 240)
                raw_image = node.get("image")
                if isinstance(raw_image, list):
                    raw_image = raw_image[0] if raw_image else None
                if isinstance(raw_image, dict):
                    raw_image = raw_image.get("url")
                image = (
                    raw_image
                    if isinstance(raw_image, str) and raw_image.startswith(("http://", "https://"))
                    else None
                )
                pid = "import-" + product_slug(name)
                found[pid] = {
                    "id": pid,
                    "name": name,
                    "description": description,
                    "category": categorize_product(name, description),
                    "price": price,
                    "image": image,
                    "badge": "ИМПОРТ",
                    "source": "import",
                }

        for value in node.values():
            visit(value)

    for match in LD_JSON_RE.finditer(html or ""):
        try:
            visit(json.loads(match.group(1).strip()))
        except Exception:
            continue

    return list(found.values())[:100]