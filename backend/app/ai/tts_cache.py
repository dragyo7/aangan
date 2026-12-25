"""Secure, tenant-scoped, content-addressed cache & single-flight coordinator for Bulbul TTS.

Isolation & concurrency invariants:
  * Every cache key MUST include a non-empty `cache_scope` (e.g., `owner:<user_id>`
    or `elder_link:<link_id>`). Identical greetings across different families or
    users NEVER share a cache entry (fail-closed if scope is blank).
  * Keys are SHA-256 hashes over scope hash, text, language_code, model, speaker,
    pace, and speech_sample_rate.
  * Raw text, user IDs, and elder tokens are NEVER stored as plaintext metadata
    or logged. Only SHA-256 scope hashes are retained for targeted eviction and
    monotonic generation tracking.
  * Scope generation guard (SR-05): `evict_scope()` increments the scope's
    generation counter so an in-flight TTS request started BEFORE revocation or
    deletion CANNOT resurrect revoked audio back into RAM.
  * Per-key single-flight lock (SR-01): concurrent identical cold requests on the
    same event loop coalesce onto ONE upstream Sarvam synthesis call, while
    unrelated keys synthesize concurrently. Locks are ref-counted and cleaned up.
  * Bounded by entry count, total memory bytes, and TTL (LRU eviction).
  * Only successful live audio synthesis results are cached (never fallbacks).
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import threading
import time
from collections import OrderedDict
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import AsyncIterator

from app.ai.base import SynthesisResult

_DEFAULT_TTL_SECONDS = 24 * 60 * 60  # 24 hours
_DEFAULT_MAX_ENTRIES = 128
_DEFAULT_MAX_TOTAL_BYTES = 24 * 1024 * 1024  # 24 MB base64 cap


@dataclass(frozen=True)
class _TtsCacheEntry:
    expires_at: float
    scope_hash: str
    size_bytes: int
    char_count: int
    result: SynthesisResult


@dataclass
class _KeyLockEntry:
    lock: asyncio.Lock
    waiters: int = 0


def _hash_scope(scope: str) -> str:
    return hashlib.sha256(scope.encode("utf-8")).hexdigest()


def build_tts_cache_key(
    *,
    scope: str,
    text: str,
    language_code: str,
    model: str,
    speaker: str,
    pace: float,
    sample_rate: int,
) -> str:
    cleaned_scope = scope.strip()
    if not cleaned_scope:
        raise ValueError("TTS cache_scope must be non-empty to enforce family/user isolation.")
    payload = json.dumps(
        {
            "v": 1,
            "scope_hash": _hash_scope(cleaned_scope),
            "text": text,
            "language_code": language_code,
            "model": model,
            "speaker": speaker,
            "pace": round(float(pace), 4),
            "sample_rate": int(sample_rate),
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class ScopedTtsCache:
    """Thread-safe bounded LRU cache with generation guards, single-flight locks & metrics."""

    def __init__(
        self,
        *,
        max_entries: int = _DEFAULT_MAX_ENTRIES,
        max_total_bytes: int = _DEFAULT_MAX_TOTAL_BYTES,
        default_ttl_seconds: float = _DEFAULT_TTL_SECONDS,
    ) -> None:
        self.max_entries = max_entries
        self.max_total_bytes = max_total_bytes
        self.default_ttl_seconds = default_ttl_seconds
        self._lock = threading.Lock()
        self._entries: OrderedDict[str, _TtsCacheEntry] = OrderedDict()
        self._scope_generations: dict[str, int] = {}
        self._key_locks: dict[tuple[int, str], _KeyLockEntry] = {}
        self._total_bytes = 0
        self._hits = 0
        self._misses = 0
        self._evictions = 0
        self._chars_saved = 0
        self._stale_writes_blocked = 0

    def _purge_expired_locked(self, now: float) -> None:
        expired_keys = [k for k, entry in self._entries.items() if now >= entry.expires_at]
        for k in expired_keys:
            removed = self._entries.pop(k)
            self._total_bytes -= removed.size_bytes
            self._evictions += 1

    def get_scope_generation(self, scope: str) -> int:
        cleaned = scope.strip()
        if not cleaned:
            raise ValueError("TTS cache_scope must be non-empty to enforce family/user isolation.")
        scope_hash = _hash_scope(cleaned)
        with self._lock:
            return self._scope_generations.get(scope_hash, 0)

    @asynccontextmanager
    async def single_flight(self, key: str) -> AsyncIterator[None]:
        """Serialize concurrent cold synthesis calls for the exact same cache key.

        Scoped by `(running_event_loop_id, cache_key)` so unrelated keys stay
        concurrent and lock entries are removed automatically once idle.
        """
        loop_id = id(asyncio.get_running_loop())
        lock_key = (loop_id, key)
        with self._lock:
            entry = self._key_locks.get(lock_key)
            if entry is None:
                entry = _KeyLockEntry(lock=asyncio.Lock(), waiters=0)
                self._key_locks[lock_key] = entry
            entry.waiters += 1

        try:
            async with entry.lock:
                yield
        finally:
            with self._lock:
                entry.waiters -= 1
                if entry.waiters <= 0 and self._key_locks.get(lock_key) is entry:
                    self._key_locks.pop(lock_key, None)

    def get(self, key: str) -> SynthesisResult | None:
        now = time.monotonic()
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                self._misses += 1
                return None
            if now >= entry.expires_at:
                self._entries.pop(key, None)
                self._total_bytes -= entry.size_bytes
                self._evictions += 1
                self._misses += 1
                return None
            self._entries.move_to_end(key)
            self._hits += 1
            self._chars_saved += entry.char_count
            return entry.result

    def set(
        self,
        key: str,
        *,
        scope: str,
        result: SynthesisResult,
        char_count: int,
        ttl_seconds: float | None = None,
        expected_generation: int | None = None,
    ) -> bool:
        if not result.available or not result.audio_base64 or not result.audio_base64.strip():
            return False
        cleaned_scope = scope.strip()
        if not cleaned_scope:
            raise ValueError("TTS cache_scope must be non-empty to enforce family/user isolation.")
        size_bytes = len(result.audio_base64.encode("ascii", errors="ignore"))
        if size_bytes > self.max_total_bytes:
            return False

        now = time.monotonic()
        ttl = self.default_ttl_seconds if ttl_seconds is None else max(1.0, float(ttl_seconds))
        scope_hash = _hash_scope(cleaned_scope)

        with self._lock:
            # SR-05: refuse write if the scope was revoked/evicted while synthesis was in flight.
            if expected_generation is not None:
                current_gen = self._scope_generations.get(scope_hash, 0)
                if current_gen != expected_generation:
                    self._stale_writes_blocked += 1
                    return False

            self._purge_expired_locked(now)
            existing = self._entries.pop(key, None)
            if existing is not None:
                self._total_bytes -= existing.size_bytes

            while self._entries and (
                len(self._entries) >= self.max_entries
                or (self._total_bytes + size_bytes) > self.max_total_bytes
            ):
                _, oldest = self._entries.popitem(last=False)
                self._total_bytes -= oldest.size_bytes
                self._evictions += 1

            self._entries[key] = _TtsCacheEntry(
                expires_at=now + ttl,
                scope_hash=scope_hash,
                size_bytes=size_bytes,
                char_count=max(0, int(char_count)),
                result=result,
            )
            self._total_bytes += size_bytes
        return True

    def evict_scope(self, scope: str) -> int:
        """Remove all cached entries for a scope and bump its generation to block in-flight writes."""
        cleaned = scope.strip()
        if not cleaned:
            return 0
        target_hash = _hash_scope(cleaned)
        removed_count = 0
        with self._lock:
            self._scope_generations[target_hash] = self._scope_generations.get(target_hash, 0) + 1
            keys_to_remove = [k for k, e in self._entries.items() if e.scope_hash == target_hash]
            for k in keys_to_remove:
                removed = self._entries.pop(k)
                self._total_bytes -= removed.size_bytes
                removed_count += 1
        return removed_count

    def active_lock_count(self) -> int:
        """Return active single-flight lock count (used by leak regression tests)."""
        with self._lock:
            return len(self._key_locks)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self._scope_generations.clear()
            self._key_locks.clear()
            self._total_bytes = 0
            self._hits = 0
            self._misses = 0
            self._evictions = 0
            self._chars_saved = 0
            self._stale_writes_blocked = 0

    def stats(self) -> dict[str, int]:
        """Return non-PII operational metrics."""
        with self._lock:
            return {
                "entries": len(self._entries),
                "bytes_used": self._total_bytes,
                "hits": self._hits,
                "misses": self._misses,
                "evictions": self._evictions,
                "chars_saved": self._chars_saved,
                "stale_writes_blocked": self._stale_writes_blocked,
                "active_locks": len(self._key_locks),
            }


tts_cache = ScopedTtsCache()
