"""HTTP-клиент для FastAPI (совместимо с Python 3.9)."""
from __future__ import annotations

from typing import List, Optional

import requests


class ApiError(Exception):
    """Ошибка запроса к API."""


class ApiClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8000", timeout: float = 8.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers["Accept"] = "application/json"

    def _request(self, method: str, path: str, **kwargs):
        url = self.base_url + path
        try:
            response = self.session.request(method, url, timeout=self.timeout, **kwargs)
        except requests.RequestException as exc:
            raise ApiError(f"Нет связи с сервером: {exc}") from exc
        if not response.ok:
            try:
                payload = response.json()
                detail = payload.get("detail") if isinstance(payload, dict) else None
                if isinstance(detail, list) and detail:
                    detail = detail[0].get("msg", str(detail))
            except Exception:
                detail = response.text[:200]
            raise ApiError(str(detail or f"HTTP {response.status_code}"))
        return response.json()

    def health(self) -> bool:
        try:
            self._request("GET", "/api/health")
            return True
        except ApiError:
            return False

    def get_catalog(self, category: Optional[str] = None, q: Optional[str] = None) -> List[dict]:
        params = {}
        if category and category != "Все товары":
            params["category"] = category
        if q:
            params["q"] = q
        data = self._request("GET", "/api/catalog", params=params)
        return list(data.get("products") or [])

    def create_order(self, name: str, phone: str, items: List[dict]) -> dict:
        payload = {"name": name, "phone": phone, "items": items}
        return self._request("POST", "/api/orders", json=payload)

    def import_html(self, html: str) -> dict:
        return self._request("POST", "/api/import", json={"html": html})