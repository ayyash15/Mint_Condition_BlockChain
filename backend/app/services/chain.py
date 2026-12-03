"""Client for Hafees's blockchain-service. Only the commitment C + an opaque ref are ever sent."""
import httpx

from ..config import settings


class ChainError(Exception):
    pass


class ChainClient:
    def __init__(self, base_url: str | None = None, key: str | None = None, timeout: float = 15.0):
        self.base = (base_url or settings.chain_service_url).rstrip("/")
        self.key = key if key is not None else settings.chain_service_key
        self.timeout = timeout

    def _req(self, method: str, path: str, **kw) -> dict:
        try:
            r = httpx.request(method, self.base + path, headers={"X-Service-Key": self.key}, timeout=self.timeout, **kw)
        except httpx.HTTPError as e:
            raise ChainError(f"unreachable: {e}") from e
        if r.status_code >= 400:
            raise ChainError(f"{r.status_code} {r.text[:200]}")
        return r.json()

    def anchor(self, idempotency_key: str, commitment: str, ref: str) -> dict:
        return self._req("POST", "/anchor", json={"idempotency_key": idempotency_key, "commitment": commitment, "ref": ref})

    def tx_status(self, tx_id: str) -> dict:
        return self._req("GET", f"/tx/{tx_id}")

    def tx_metadata(self, tx_id: str) -> dict:
        return self._req("GET", f"/tx/{tx_id}/metadata")


def get_chain() -> ChainClient:
    return ChainClient()
