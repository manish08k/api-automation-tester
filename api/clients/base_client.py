"""
Base HTTP client all resource clients inherit from.

Wraps httpx, logs every request/response (with secrets redacted), and
attaches request/response details to the Allure report so failures are
debuggable straight from the report.
"""
import json
import time
from typing import Optional

import allure
import httpx

from config.settings import get_config
from utils.logger import get_logger, redact

logger = get_logger(__name__)


class BaseAPIClient:
    def __init__(self, base_url: Optional[str] = None, token: Optional[str] = None):
        config = get_config()
        self.base_url = base_url or config.base_url
        self.timeout = config.request_timeout
        self.token = token
        self._client = httpx.Client(base_url=self.base_url, timeout=self.timeout)

    def set_token(self, token: str) -> None:
        self.token = token

    def _headers(self, extra: Optional[dict] = None) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if extra:
            headers.update(extra)
        return headers

    def request(
        self,
        method: str,
        path: str,
        json_body: Optional[dict] = None,
        params: Optional[dict] = None,
        headers: Optional[dict] = None,
        auth_required: bool = True,
    ) -> httpx.Response:
        use_headers = self._headers(headers)
        if not auth_required:
            use_headers.pop("Authorization", None)

        start = time.perf_counter()
        response = self._client.request(
            method, path, json=json_body, params=params, headers=use_headers
        )
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)

        self._log_and_attach(method, path, json_body, params, response, elapsed_ms)
        return response

    def _log_and_attach(self, method, path, json_body, params, response, elapsed_ms):
        safe_body = redact(json_body) if json_body else None
        logger.info(
            "%s %s | params=%s body=%s -> status=%s (%sms)",
            method, path, params, safe_body, response.status_code, elapsed_ms,
        )

        try:
            response_payload = response.json()
        except ValueError:
            response_payload = response.text

        allure.attach(
            json.dumps(
                {
                    "method": method,
                    "url": str(response.request.url),
                    "params": params,
                    "request_body": safe_body,
                },
                indent=2,
                default=str,
            ),
            name="Request",
            attachment_type=allure.attachment_type.JSON,
        )
        allure.attach(
            json.dumps(
                {
                    "status_code": response.status_code,
                    "elapsed_ms": elapsed_ms,
                    "body": response_payload,
                },
                indent=2,
                default=str,
            ),
            name="Response",
            attachment_type=allure.attachment_type.JSON,
        )

    def get(self, path: str, **kwargs) -> httpx.Response:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs) -> httpx.Response:
        return self.request("POST", path, **kwargs)

    def patch(self, path: str, **kwargs) -> httpx.Response:
        return self.request("PATCH", path, **kwargs)

    def delete(self, path: str, **kwargs) -> httpx.Response:
        return self.request("DELETE", path, **kwargs)

    def close(self):
        self._client.close()
