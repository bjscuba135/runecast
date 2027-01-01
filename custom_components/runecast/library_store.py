"""Persistent Home Assistant storage wrapper for the RuneShard Library."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .library import (
    MAX_ACTIVITY_LOG,
    append_activity_entry,
    delete_shard_item,
    find_shard_by_uid,
    find_shard_for_card,
    link_problem,
    merge_library_import,
    normalize_activity_entry,
    normalize_default_styles,
    normalize_shard_item,
    normalize_uid,
    upsert_shard_item,
)
from .ndef import ShardPayload

_LOGGER = logging.getLogger(__name__)

LIBRARY_STORAGE_VERSION = 1
SCAN_SAVE_DELAY_SECONDS = 15
LIBRARY_STORAGE_KEY = f"{DOMAIN}.library"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class RuneShardLibrary:
    """Singleton store managing saved RuneShards & scan history in `.storage/runecast.library`."""

    def __init__(self, hass: HomeAssistant) -> None:
        self._store: Store[dict[str, Any]] = Store(
            hass, LIBRARY_STORAGE_VERSION, LIBRARY_STORAGE_KEY
        )
        self._items: list[dict[str, Any]] = []
        self._default_styles: dict[str, dict[str, Any]] = normalize_default_styles(None)
        self._activity_log: list[dict[str, Any]] = []
        self._loaded = False

    def _serialize(self) -> dict[str, Any]:
        return {
            "items": self._items,
            "default_styles": self._default_styles,
            "activity_log": self._activity_log,
        }

    def _save_soon(self) -> None:
        """Batch scan history writes: the file can be large when it holds artwork.

        Home Assistant flushes a pending save when it shuts down.
        """
        self._store.async_delay_save(self._serialize, SCAN_SAVE_DELAY_SECONDS)

    async def async_load(self) -> list[dict[str, Any]]:
        """Load library items, default card styles, and scan log from storage."""
        if self._loaded:
            return self.list_items()
        data = await self._store.async_load()
        raw_items = data.get("items") if isinstance(data, dict) else None
        raw_defaults = data.get("default_styles") if isinstance(data, dict) else None
        raw_activity = data.get("activity_log") if isinstance(data, dict) else None
        cleaned: list[dict[str, Any]] = []
        if isinstance(raw_items, list):
            for entry in raw_items:
                try:
                    cleaned.append(normalize_shard_item(entry, stored=True))
                except ValueError as err:
                    _LOGGER.warning("Skipping invalid stored RuneShard item: %s", err)
        cleaned_activity: list[dict[str, Any]] = []
        if isinstance(raw_activity, list):
            for entry in raw_activity[:MAX_ACTIVITY_LOG]:
                if isinstance(entry, dict):
                    cleaned_activity.append(normalize_activity_entry(entry))
        self._items = cleaned
        self._default_styles = normalize_default_styles(raw_defaults)
        self._activity_log = cleaned_activity
        self._loaded = True
        return self.list_items()

    def list_items(self) -> list[dict[str, Any]]:
        """Return a shallow copy of all stored library shards."""
        return [dict(item) for item in self._items]

    def list_activity(self) -> list[dict[str, Any]]:
        """Return persisted recent NFC scan / burn activity entries (newest first)."""
        return [dict(entry) for entry in self._activity_log]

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
        await self._store.async_save(self._serialize())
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

    def find_for_card(
        self, card: ShardPayload, *, shard_id: str = "", uid: str | None = None
    ) -> dict[str, Any] | None:
        """Find the shard a card belongs to."""
        match = find_shard_for_card(self._items, card, shard_id=shard_id, uid=uid)
        return dict(match) if match is not None else None

    def remember_media(self, shard_id: str, details: dict[str, Any]) -> bool:
        """Fill in what was learnt about a shard's media. Returns True if it changed.

        The link always follows the item that was found. Other details are only
        filled in, so they never contradict cards that have already been burned.
        """
        for index, item in enumerate(self._items):
            if item.get("id") != shard_id:
                continue
            updated = dict(item)
            for key, value in details.items():
                if key == "link" or not updated.get(key):
                    updated[key] = value
            if updated == item:
                return False
            self._items = [*self._items[:index], updated, *self._items[index + 1 :]]
            self._save_soon()
            return True
        return False

    async def async_upsert(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Insert or update a shard and persist immediately."""
        if not self._loaded:
            await self.async_load()
        new_items, saved = upsert_shard_item(self._items, payload)
        self._items = new_items
        await self._store.async_save(self._serialize())
        return dict(saved)

    def link_problem(self, shard_id: str, raw_uid: str) -> str:
        """Return what linking this card would undo, or ``""`` if nothing."""
        return link_problem(self._items, shard_id, raw_uid)

    async def async_link_card(self, shard_id: str, raw_uid: str) -> None:
        """Link a card to one shard only. An empty ``shard_id`` just unlinks it."""
        if not self._loaded:
            await self.async_load()
        uid = normalize_uid(raw_uid)
        for item in self._items:
            if item["id"] == shard_id:
                item["uid"] = uid
            elif uid and normalize_uid(item.get("uid")) == uid:
                item["uid"] = ""
        await self._store.async_save(self._serialize())

    async def async_delete(self, shard_id: str) -> bool:
        """Delete a shard by ID and persist if removed."""
        if not self._loaded:
            await self.async_load()
        new_items, deleted = delete_shard_item(self._items, shard_id)
        if deleted:
            self._items = new_items
            await self._store.async_save(self._serialize())
        return deleted

    async def async_record_activity(
        self, entry: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Append a scan / burn entry to the persisted 30-item activity log."""
        if not self._loaded:
            await self.async_load()
        self._activity_log = append_activity_entry(
            self._activity_log, entry, max_entries=MAX_ACTIVITY_LOG
        )
        self._save_soon()
        return self.list_activity()

    async def async_clear_activity(self) -> None:
        """Clear the persisted scan activity log."""
        if not self._loaded:
            await self.async_load()
        self._activity_log = []
        await self._store.async_save(self._serialize())

    async def async_record_seen(
        self,
        shard_id: str,
        *,
        room: str = "",
        device_id: str = "",
    ) -> dict[str, Any] | None:
        """Stamp ``last_seen_at/room/device_id`` on the matching Library shard."""
        if not self._loaded:
            await self.async_load()
        match = self.get_by_id(shard_id)
        if match is None:
            return None

        stamp = _utc_now_iso()
        target_id = str(match["id"])
        updated_item: dict[str, Any] | None = None
        new_items: list[dict[str, Any]] = []
        for it in self._items:
            if it.get("id") == target_id:
                copy_it = dict(it)
                copy_it["last_seen_at"] = stamp
                copy_it["last_seen_room"] = str(room or "").strip()
                copy_it["last_seen_device_id"] = str(device_id or "").strip()
                new_items.append(copy_it)
                updated_item = copy_it
            else:
                new_items.append(it)
        if updated_item is not None:
            self._items = new_items
            self._save_soon()
            return dict(updated_item)
        return None

    async def async_mark_workflow(
        self,
        shard_ids: list[str],
        *,
        burned: bool | None = None,
        printed: bool | None = None,
        favorite: bool | None = None,
    ) -> list[dict[str, Any]]:
        """Update workflow flags (``burned_at``, ``printed_at``, ``favorite``) on shards."""
        if not self._loaded:
            await self.async_load()
        targets = {str(sid or "").strip() for sid in shard_ids if str(sid or "").strip()}
        if not targets:
            return self.list_items()
        stamp = _utc_now_iso()
        changed = False
        new_items: list[dict[str, Any]] = []
        for it in self._items:
            if str(it.get("id") or "") in targets:
                copy_it = dict(it)
                if burned is not None:
                    copy_it["burned_at"] = stamp if burned else ""
                if printed is not None:
                    copy_it["printed_at"] = stamp if printed else ""
                if favorite is not None:
                    copy_it["favorite"] = bool(favorite)
                copy_it["updated_at"] = stamp
                new_items.append(copy_it)
                changed = True
            else:
                new_items.append(it)
        if changed:
            self._items = new_items
            await self._store.async_save(self._serialize())
        return self.list_items()

    def export_bundle(self) -> dict[str, Any]:
        """Return a portable JSON backup bundle of the entire Library."""
        return {
            "schema_version": 1,
            "exported_at": _utc_now_iso(),
            "items": self.list_items(),
            "default_styles": self.get_default_styles(),
        }

    async def async_import_bundle(
        self, bundle: dict[str, Any], *, replace: bool = False
    ) -> dict[str, Any]:
        """Import a JSON backup bundle (safe merge by default, or replace all)."""
        if not self._loaded:
            await self.async_load()
        raw_items = bundle.get("items") if isinstance(bundle, dict) else None
        if not isinstance(raw_items, list):
            raise ValueError("Invalid backup file: missing 'items' list")
        new_items, stats = merge_library_import(
            self._items, raw_items, replace=replace
        )
        self._items = new_items
        raw_defaults = bundle.get("default_styles")
        if isinstance(raw_defaults, dict):
            if replace:
                self._default_styles = normalize_default_styles(raw_defaults)
            else:
                merged_defs = dict(self._default_styles)
                for k, v in raw_defaults.items():
                    if isinstance(v, dict):
                        merged_defs[str(k).strip().lower()] = v
                self._default_styles = normalize_default_styles(merged_defs)
        await self._store.async_save(self._serialize())
        return {
            "items": self.list_items(),
            "default_styles": self.get_default_styles(),
            "stats": stats,
        }


async def async_get_library(hass: HomeAssistant) -> RuneShardLibrary:
    """Return the loaded RuneShardLibrary singleton stored under hass.data."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    library: RuneShardLibrary | None = domain_data.get("library")
    if library is None:
        library = RuneShardLibrary(hass)
        domain_data["library"] = library
    await library.async_load()
    return library
