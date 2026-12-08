"""Model catalogue loader.

The data lives in ``catalog.json`` so it can be updated without touching code.
"""

import json
import os

CATALOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalog.json")

USES = ("chat", "coding", "reasoning", "vision", "small", "embeddings")

_REQUIRED = {
    "tag": str,
    "name": str,
    "params_b": (int, float),
    "active_b": (int, float),
    "download_gb": (int, float),
    "max_ctx": int,
    "layers": int,
    "kv_gb_per_1k": (int, float),
    "uses": list,
    "quality": int,
}

_cache = None


def validate(data):
    """Raise ValueError if the catalogue is malformed. Returns the model list."""
    if not isinstance(data, dict) or not isinstance(data.get("models"), list):
        raise ValueError("catalogue must be an object with a 'models' list")
    if not data.get("last_updated"):
        raise ValueError("catalogue needs a 'last_updated' date")
    seen = set()
    for i, m in enumerate(data["models"]):
        for key, typ in _REQUIRED.items():
            if not isinstance(m.get(key), typ) or isinstance(m.get(key), bool):
                raise ValueError("model #%d (%s): field %r missing or wrong type" % (i, m.get("tag"), key))
        if ":" not in m["tag"]:
            raise ValueError("model %s: tag must look like name:tag" % m["tag"])
        if m["tag"] in seen:
            raise ValueError("duplicate tag %s" % m["tag"])
        seen.add(m["tag"])
        if m["active_b"] > m["params_b"]:
            raise ValueError("model %s: active_b > params_b" % m["tag"])
        bad = [u for u in m["uses"] if u not in USES]
        if bad or not m["uses"]:
            raise ValueError("model %s: unknown uses %s" % (m["tag"], bad))
        usage = m.get("usage_gb")
        if usage is not None and (not isinstance(usage, (int, float)) or usage < m["download_gb"]):
            raise ValueError("model %s: usage_gb must be null or >= download_gb" % m["tag"])
    return data["models"]


def load(path=None):
    """Return the parsed catalogue dict (cached for the default path)."""
    global _cache
    if path is None and _cache is not None:
        return _cache
    with open(path or CATALOG_PATH, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    validate(data)
    for m in data["models"]:
        m["moe"] = bool(m.get("moe", False))
    if path is None:
        _cache = data
    return data


def models():
    return load()["models"]


def last_updated():
    return load()["last_updated"]


def get(tag):
    tag = normalize_tag(tag)
    for m in models():
        if m["tag"] == tag:
            return m
    return None


def normalize_tag(tag):
    tag = (tag or "").strip()
    if tag and ":" not in tag:
        tag += ":latest"
    return tag
