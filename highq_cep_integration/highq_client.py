import time

import requests

from .config import Config
from .token_store import load_token_cache, save_token_cache


class HighQClient:
    """Cliente REST para a API do HighQ (spec: giaccio 5.11.1, api/swagger.json).

    Autenticacao: OAuth2 authorization_code. O primeiro refresh_token deve
    ser gerado uma unica vez com `python -m highq_cep_integration.get_token`.
    Este cliente troca esse refresh_token por access_token conforme necessario.
    """

    def __init__(self, config: Config):
        self.config = config
        self._access_token = None
        self._token_expires_at = 0

    def _current_refresh_token(self) -> str:
        cache = load_token_cache(self.config.token_cache_file)
        return cache.get("refresh_token") or self.config.refresh_token

    def _fetch_token(self) -> None:
        refresh_token = self._current_refresh_token()
        if not refresh_token:
            raise RuntimeError(
                "Nenhum refresh_token disponivel. Rode "
                "'python -m highq_cep_integration.get_token' primeiro."
            )

        resp = requests.post(
            self.config.token_url,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": self.config.client_id,
                "client_secret": self.config.client_secret,
            },
            timeout=30,
        )
        resp.raise_for_status()
        payload = resp.json()

        self._access_token = payload["access_token"]
        expires_in = int(payload.get("expires_in", 3600))
        self._token_expires_at = time.time() + expires_in - 60

        # alguns servidores OAuth2 rotacionam o refresh_token a cada troca
        new_refresh_token = payload.get("refresh_token")
        if new_refresh_token and new_refresh_token != refresh_token:
            save_token_cache(self.config.token_cache_file, {"refresh_token": new_refresh_token})

    def _headers(self) -> dict:
        if not self._access_token or time.time() >= self._token_expires_at:
            self._fetch_token()
        return {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def get_columns(self) -> list[dict]:
        url = (
            f"{self.config.base_url}/{self.config.columns_api_version}"
            f"/isheets/{self.config.isheet_id}/columns"
        )
        resp = requests.get(url, headers=self._headers(), timeout=30)
        resp.raise_for_status()
        return resp.json().get("column", [])

    def get_items_page(self, offset: int, limit: int = 100) -> dict:
        url = (
            f"{self.config.base_url}/{self.config.items_api_version}"
            f"/isheet/{self.config.isheet_id}/items"
        )
        params = {"limit": limit, "offset": offset}
        resp = requests.get(url, headers=self._headers(), params=params, timeout=30)
        resp.raise_for_status()
        return resp.json()["isheet"]

    def iter_items(self, page_size: int = 100):
        offset = 0
        total = None
        while True:
            isheet = self.get_items_page(offset=offset, limit=page_size)
            items = isheet.get("data", {}).get("item", [])
            if isinstance(items, dict):
                items = [items]
            for item in items:
                yield item
            if total is None:
                total = int(isheet.get("recordcount", 0))
            offset += len(items)
            if not items or offset >= total:
                break

    def update_item(self, item_id: str, column_updates: dict) -> None:
        """column_updates: {attributecolumnid (int): valor (str)}"""
        url = (
            f"{self.config.base_url}/{self.config.items_api_version}"
            f"/isheet/{self.config.isheet_id}/items/{item_id}"
        )
        body = {
            "data": {
                "item": [
                    {
                        "itemid": str(item_id),
                        "column": [
                            {"attributecolumnid": columnid, "rawdata": {"value": str(value)}}
                            for columnid, value in column_updates.items()
                        ],
                    }
                ]
            }
        }
        resp = requests.put(url, headers=self._headers(), json=body, timeout=30)
        resp.raise_for_status()
