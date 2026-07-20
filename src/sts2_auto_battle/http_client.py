from __future__ import annotations

import http.client
import json
from dataclasses import dataclass, field
from urllib.parse import urlparse


@dataclass(slots=True)
class JsonHttpClient:
    """Small keep-alive JSON client for low-latency localhost bridge calls."""

    base_url: str
    timeout_seconds: float
    _host: str = field(init=False)
    _port: int = field(init=False)
    _base_path: str = field(init=False)
    _connection: http.client.HTTPConnection | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        parsed = urlparse(self.base_url.rstrip("/"))
        if parsed.scheme != "http":
            raise ValueError("Bridge client currently supports only http:// URLs")
        self._host = parsed.hostname or "127.0.0.1"
        self._port = parsed.port or 80
        self._base_path = parsed.path.rstrip("/")

    def get_json(self, path: str) -> dict:
        return self._request_json("GET", path)

    def post_json(self, path: str, payload: dict) -> dict:
        return self._request_json("POST", path, payload)

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def _request_json(self, method: str, path: str, payload: dict | None = None) -> dict:
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        try:
            return self._send(method, path, body, headers)
        except (OSError, http.client.HTTPException):
            self.close()
            return self._send(method, path, body, headers)

    def _send(self, method: str, path: str, body: bytes | None, headers: dict[str, str]) -> dict:
        connection = self._get_connection()
        connection.request(method, self._base_path + path, body=body, headers=headers)
        response = connection.getresponse()
        response_body = response.read().decode("utf-8")
        if response.status >= 400:
            raise RuntimeError(f"Bridge HTTP {response.status}: {response_body}")
        return json.loads(response_body or "{}")

    def _get_connection(self) -> http.client.HTTPConnection:
        if self._connection is None:
            self._connection = http.client.HTTPConnection(self._host, self._port, timeout=self.timeout_seconds)
        return self._connection
