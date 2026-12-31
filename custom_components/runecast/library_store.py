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
    normalize_default_styles,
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
        self._default_styles: dict[str, dict[str, Any]] = normalize_default_styles(None)
        self._loaded = False

    async def async_load(self) -> list[dict[str, Any]]:
        """Load library items and default card styles from storage (idempotent)."""
        if self._loaded:
            return self.list_items()
        data = await self._store.async_load()
        raw_items = data.get("items") if isinstance(data, dict) else None
        raw_defaults = data.get("default_styles") if isinstance(data, dict) else None
        cleaned: list[dict[str, Any]] = []
        if isinstance(raw_items, list):
            for entry in raw_items:
                try:
                    cleaned.append(normalize_shard_item(entry))
                except ValueError as err:
                    _LOGGER.warning("Skipping invalid stored RuneShard item: %s", err)
        self._items = cleaned
        self._default_styles = normalize_default_styles(raw_defaults)
        self._loaded = True
        return self.list_items()

    def list_items(self) -> list[dict[str, Any]]:
        """Return a shallow copy of all stored library shards."""
        return [dict(item) for item in self._items]

    def get_default_styles(self) -> dict[str, dict[str, Any]]:
        """Return a copy of per-category default CR80 card styles."""
        return {cat: dict(style) for cat, style in self._default_styles.items()}

    async def async_set_default_styles(
        self, updates: dict[str, Any] | None, *, reset: bool = False
    ) -> dict[str, dict[str, Any]]:
        """Merge updates (or reset) per-category default styles and persist."""
        if not self._loaded:
            await self.async_load()
        if reset:
            self._default_styles = normalize_default_styles(None)
        else:
            merged: dict[str, Any] = dict(self._default_styles)
            if isinstance(updates, dict):
                for key, val in updates.items():
                    if isinstance(val, dict):
                        merged[str(key).strip().lower()] = val
            self._default_styles = normalize_default_styles(merged)
        await self._store.async_save(
            {"items": self._items, "default_styles": self._default_styles}
        )
        return self.get_default_styles()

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
        await self._store.async_save(
            {"items": self._items, "default_styles": self._default_styles}
        )
        return dict(saved)

    async def async_delete(self, shard_id: str) -> bool:
        """Delete a shard by ID and persist if removed."""
        if not self._loaded:
            await self.async_load()
        new_items, deleted = delete_shard_item(self._items, shard_id)
        if deleted:
            self._items = new_items
            await self._store.async_save(
                {"items": self._items, "default_styles": self._default_styles}
            )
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
