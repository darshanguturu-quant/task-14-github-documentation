# API Reference Guide

Detailed method signatures and options for RequestsLite.

## `request` Function

Primary method for executing network requests.

| Parameter | Type | Description | Default |
|---|---|---|---|
| `method` | `str` | HTTP Method string | required |
| `url` | `str` | Remote endpoint URI | required |
| `headers` | `Optional[dict]` | Dictionary of HTTP headers | `None` |
| `verify_ssl` | `bool` | Deprecated SSL verification flag | `True` |

## `purge_cache` Function

> Permanently clears all cached response objects from the filesystem.

```python
from src.client import purge_cache

purge_cache()
```
