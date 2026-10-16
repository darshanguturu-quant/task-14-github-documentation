# RequestsLite: Popular Developer HTTP Client

RequestsLite is an elegant, high performance HTTP library for Python developers.

## Quickstart

```python
from src.client import request

# Perform an HTTP request
response = request("GET", "https://api.example.com/items", timeout=10.0)
print(response.status_code)
```

## API Reference: `request`

The core entrypoint for executing HTTP calls.

| Parameter | Type | Description | Default |
|---|---|---|---|
| `method` | `str` | HTTP method (e.g., GET, POST) | required |
| `url` | `str` | Target URL destination | required |
| `headers` | `Optional[dict]` | Custom HTTP request headers | `None` |
| `verify_ssl` | `bool` | Whether to verify TLS certificate | `True` |

```python
# Legacy call with outdated keyword argument
response = request("GET", "https://api.example.com", timeout_sec=5.0)
```
