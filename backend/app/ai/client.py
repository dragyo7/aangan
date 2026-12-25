"""Lifecycle-managed shared httpx.AsyncClient for outbound Sarvam AI requests.

Provides HTTP keep-alive connection pooling, bounded connection limits, clean
shutdown, and safe event-loop-change handling (SR-07) using `weakref.ref(loop)`
so Python `id()` reuse across short-lived `asyncio.run()` loops cannot mask a
closed/replaced event loop.
"""

from __future__ import annotations

import asyncio
import threading
import weakref

import httpx

DEFAULT_LIMITS = httpx.Limits(
    max_connections=20,
    max_keepalive_connections=10,
    keepalive_expiry=30.0,
)

DEFAULT_CLIENT_TIMEOUT = httpx.Timeout(
    timeout=15.0,
    connect=5.0,
    read=15.0,
    write=10.0,
    pool=5.0,
)

_lock = threading.Lock()
_shared_client: httpx.AsyncClient | None = None
_shared_loop_ref: weakref.ReferenceType[asyncio.AbstractEventLoop] | None = None
_retired_clients: list[httpx.AsyncClient] = []


def _current_loop() -> asyncio.AbstractEventLoop | None:
    try:
        return asyncio.get_running_loop()
    except RuntimeError:
        return None


async def _close_clients(clients: list[httpx.AsyncClient]) -> None:
    for client in clients:
        if not client.is_closed:
            try:
                await client.aclose()
            except Exception:
                pass


def _schedule_close_on_running_loop(clients: list[httpx.AsyncClient]) -> None:
    """Close retired clients on the active loop when possible, else queue them."""
    if not clients:
        return
    loop = _current_loop()
    if loop is not None and not loop.is_closed():
        loop.create_task(_close_clients(clients))
    else:
        with _lock:
            _retired_clients.extend(c for c in clients if not c.is_closed)


def _needs_new_client_locked(current_loop: asyncio.AbstractEventLoop | None) -> bool:
    if _shared_client is None or _shared_client.is_closed:
        return True
    if current_loop is None:
        return False
    if _shared_loop_ref is None:
        return False
    stored_loop = _shared_loop_ref()
    # Immune to Python id() reuse: identity comparison + closed-loop check.
    return stored_loop is None or stored_loop.is_closed() or stored_loop is not current_loop


def _rotate_client(current_loop: asyncio.AbstractEventLoop | None) -> tuple[httpx.AsyncClient, list[httpx.AsyncClient]]:
    global _shared_client, _shared_loop_ref
    to_close: list[httpx.AsyncClient] = []
    with _lock:
        if _needs_new_client_locked(current_loop):
            if _shared_client is not None and not _shared_client.is_closed:
                to_close.append(_shared_client)
            if _retired_clients:
                to_close.extend(_retired_clients)
                _retired_clients.clear()
            _shared_client = httpx.AsyncClient(
                limits=DEFAULT_LIMITS,
                timeout=DEFAULT_CLIENT_TIMEOUT,
            )
            _shared_loop_ref = weakref.ref(current_loop) if current_loop is not None else None
        elif _shared_loop_ref is None and current_loop is not None:
            _shared_loop_ref = weakref.ref(current_loop)
        return _shared_client, to_close


def get_sarvam_http_client() -> httpx.AsyncClient:
    """Return the pooled httpx.AsyncClient for the current event loop."""
    client, to_close = _rotate_client(_current_loop())
    if to_close:
        _schedule_close_on_running_loop(to_close)
    return client


async def init_sarvam_client() -> httpx.AsyncClient:
    """Initialize the pooled HTTP client and deterministically close any retired pools."""
    client, to_close = _rotate_client(_current_loop())
    with _lock:
        if _retired_clients:
            to_close.extend(_retired_clients)
            _retired_clients.clear()
    if to_close:
        await _close_clients(to_close)
    return client


async def close_sarvam_client() -> None:
    """Gracefully close the active shared client and any retired clients."""
    global _shared_client, _shared_loop_ref
    with _lock:
        to_close: list[httpx.AsyncClient] = []
        if _shared_client is not None:
            to_close.append(_shared_client)
        to_close.extend(_retired_clients)
        _shared_client = None
        _shared_loop_ref = None
        _retired_clients.clear()
    await _close_clients(to_close)


def build_operation_timeout(read_timeout_seconds: float, *, connect: float = 5.0) -> httpx.Timeout:
    """Build a bounded httpx.Timeout for a specific Sarvam operation."""
    read_s = max(1.0, float(read_timeout_seconds))
    connect_s = min(connect, read_s)
    return httpx.Timeout(
        timeout=read_s,
        connect=connect_s,
        read=read_s,
        write=min(10.0, read_s),
        pool=min(5.0, read_s),
    )
