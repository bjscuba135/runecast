"""Persistent Home Assistant storage wrapper for the RuneShard Library."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .library import (
    delete_shard_item,
    find_shard_by_uid,
    normalize_shard_item,
    upsert_shard_item,
)

_LOGGER = logging.getLogger(__name__)

LIBRARY_STORAGE_VERSION = 1
LIBRARY_STORAGE_KEY = f"{DOMAIN}.library"


class RuneShardLibrary:
    """Singleton store managing saved RuneShards in `.storage/runecast.library`."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(
            hass, LIBRARY_STORAGE_VERSION, LIBRARY_STORAGE_KEY
        )
        self._items: list[dict[str, Any]] = []
        self._loaded = False

    async def async_load(self) -> list[dict[str, Any]]:
        """Load library items from persistent storage (idempotent)."""
        if self._loaded:
            return self.list_items()
        data = await self._store.async_load()
        raw_items = data.get("items") if isinstance(data, dict) else None
        cleaned: list[dict[str, Any]] = []
        if isinstance(raw_items, list):
            for entry in raw_items:
                try:
                    cleaned.append(normalize_shard_item(entry))
                except ValueError as err:
                    _LOGGER.warning("Skipping invalid stored RuneShard item: %s", err)
        self._items = cleaned
        self._loaded = True
        return self.list_items()

    def list_items(self) -> list[dict[str, Any]]:
        """Return a shallow copy of all stored library shards."""
        return [dict(item) for item in self._items]

    def get_by_id(self, shard_id: str) -> dict[str, Any] | None:
        """Return a single shard by ID, or None."""
        target = str(shard_id or "").strip()
        if not target:
            return None
        match = next((it for it in self._items if it.get("id") == target), None)
        return dict(match) if match is not None else None

    def find_by_uid(self, raw_uid: str | None) -> dict[str, Any] | None:
        """Find a shard matching a physical NFC tag UID (format-agnostic)."""
        match = find_shard_by_uid(self._items, raw_uid)
        return dict(match) if match is not None else None

    async def async_upsert(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Insert or update a shard and persist immediately."""
        if not self._loaded:
            await self.async_load()
        new_items, saved = upsert_shard_item(self._items, payload)
        self._items = new_items
        await self._store.async_save({"items": self._items})
        return dict(saved)

    async def async_delete(self, shard_id: str) -> bool:
        """Delete a shard by ID and persist if removed."""
        if not self._loaded:
            await self.async_load()
        new_items, deleted = delete_shard_item(self._items, shard_id)
        if deleted:
            self._items = new_items
            await self._store.async_save({"items": self._items})
        return deleted


async def async_get_library(hass: HomeAssistant) -> RuneShardLibrary:
    """Return the loaded RuneShardLibrary singleton stored under hass.data."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    library: RuneShardLibrary | None = domain_data.get("library")
    if library is None:
        library = RuneShardLibrary(hass)
        domain_data["library"] = library
    await library.async_load()
    return library
