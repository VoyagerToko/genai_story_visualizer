from __future__ import annotations

import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Generic, TypeVar

K = TypeVar("K")
V = TypeVar("V")


@dataclass
class CacheEntry(Generic[V]):
    value: V
    expires_at: float


class TTLCache(Generic[K, V]):
    def __init__(self, ttl_seconds: int = 3600, max_items: int = 1024) -> None:
        self.ttl_seconds = ttl_seconds
        self.max_items = max_items
        self._store: OrderedDict[K, CacheEntry[V]] = OrderedDict()

    def get(self, key: K) -> V | None:
        entry = self._store.get(key)
        if not entry:
            return None

        if entry.expires_at < time.time():
            self._store.pop(key, None)
            return None

        self._store.move_to_end(key)
        return entry.value

    def set(self, key: K, value: V) -> None:
        self._purge_expired()
        if key in self._store:
            self._store.pop(key, None)

        self._store[key] = CacheEntry(
            value=value,
            expires_at=time.time() + self.ttl_seconds,
        )

        while len(self._store) > self.max_items:
            self._store.popitem(last=False)

    def _purge_expired(self) -> None:
        now = time.time()
        expired_keys = [k for k, v in self._store.items() if v.expires_at < now]
        for key in expired_keys:
            self._store.pop(key, None)
