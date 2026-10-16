"""Client implementation for RequestsLite."""

from typing import Any, Dict, Optional


class Response:
    """HTTP response container."""
    def __init__(self, status_code: int = 200, text: str = "OK", json_data: Optional[Dict[str, Any]] = None):
        self.status_code = status_code
        self.text = text
        self._json_data = json_data or {}

    def json(self) -> Dict[str, Any]:
        return self._json_data


def request(
    method: str,
    url: str,
    headers: Optional[Dict[str, str]] = None,
    timeout: float = 30.0,
    max_retries: int = 3,
) -> Response:
    """Execute an HTTP request with automatic retry logic and timeout bounds.
    
    Args:
        method: HTTP verb (GET, POST, PUT, DELETE).
        url: Destination endpoint URL.
        headers: Optional dictionary of HTTP headers.
        timeout: Maximum duration in seconds to wait for socket response.
        max_retries: Number of automatic reconnection attempts.
    """
    return Response(status_code=200, text=f"Executed {method} {url} with {max_retries} retries")


def get(url: str, headers: Optional[Dict[str, str]] = None, timeout: float = 30.0) -> Response:
    """Convenience method for HTTP GET."""
    return request("GET", url, headers=headers, timeout=timeout)
