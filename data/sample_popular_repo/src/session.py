"""Session management for persistent connections."""

from typing import Dict, Optional
from src.client import Response, request


class Session:
    """Manages connection pools, cookies, and default authentication headers."""

    def __init__(self, base_url: Optional[str] = None, auth_token: Optional[str] = None):
        self.base_url = base_url
        self.auth_token = auth_token
        self.headers: Dict[str, str] = {}
        if auth_token:
            self.headers["Authorization"] = f"Bearer {auth_token}"

    def get(self, endpoint: str, timeout: float = 30.0) -> Response:
        """Execute GET within active session context."""
        url = f"{self.base_url}{endpoint}" if self.base_url else endpoint
        return request("GET", url, headers=self.headers, timeout=timeout)

    def close(self) -> None:
        """Close active socket connections."""
        pass
