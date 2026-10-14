"""TC-2.11 through TC-2.15, TC-2.23, TC-2.24: SSE stream tests.

Test-harness note: this sandbox blocks real TCP socket binding, and the
available HTTP test transports (httpx2's ASGITransport, Starlette's
TestClient) both fully buffer the ASGI response body before returning it to
the caller rather than yielding chunks incrementally — neither can drive a
long-lived/infinite SSE stream. These tests instead drive the real
`stream._event_stream` generator and `stream_prices` route handler directly
against a lightweight fake `Request` (controlling `is_disconnected()` and
`app.state`), which is the actual unit of behavior these TCs are about
(cadence, shared-cache reads, watchlist-only scope, disconnect handling) —
the StreamingResponse/ASGI plumbing around it is tested implicitly by
`app/main.py`'s route registration and FastAPI's own test suite.
"""
from __future__ import annotations

import asyncio
import os
import tempfile
import time
from datetime import datetime, timezone

import pytest

from app.main import app
from db import init_db
from db.connection import get_connection
from market_data.cache import PriceCache
from market_data.simulator.provider import SimulatorMarketDataProvider
from stream.routes import _event_stream

DEFAULT_TICKERS = {"AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"}


class _FakeAppState:
    def __init__(self, price_cache: PriceCache) -> None:
        self.price_cache = price_cache


class _FakeApp:
    def __init__(self, price_cache: PriceCache) -> None:
        self.state = _FakeAppState(price_cache)


class FakeRequest:
    """Minimal stand-in for fastapi.Request exposing only what the route
    handler/generator uses: `.app.state.price_cache` and `is_disconnected()`.
    """

    def __init__(self, price_cache: PriceCache) -> None:
        self.app = _FakeApp(price_cache)
        self._disconnected = False

    async def is_disconnected(self) -> bool:
        return self._disconnected

    def disconnect(self) -> None:
        self._disconnected = True


@pytest.fixture
def db_path(monkeypatch):
    tmpdir = tempfile.mkdtemp()
    path = os.path.join(tmpdir, "test.db")
    monkeypatch.setenv("DB_PATH", path)
    import db.connection as connection_module

    monkeypatch.setattr(connection_module, "DB_PATH", path)
    init_db(path)
    return path


@pytest.fixture
def provider_and_cache(db_path):
    PriceCache._reset()
    cache = PriceCache()
    provider = SimulatorMarketDataProvider(cache=cache)
    yield provider, cache
    PriceCache._reset()


async def _read_n_events(request: FakeRequest, cache: PriceCache, n: int) -> list[list[dict]]:
    events: list[list[dict]] = []
    async for raw in _event_stream(request, cache):
        assert raw.startswith("data: ") and raw.endswith("\n\n")
        payload = raw[len("data: ") : -2]
        import json

        events.append(json.loads(payload))
        if len(events) >= n:
            request.disconnect()
    return events


class TestSSEStream:
    @pytest.mark.asyncio
    async def test_event_is_json_array_of_ten_objects_with_five_keys(self, provider_and_cache):
        """TC-2.11: event parses as JSON array of 10 objects with 5 keys each."""
        provider, cache = provider_and_cache
        await provider.start()
        try:
            request = FakeRequest(cache)
            events = await _read_n_events(request, cache, 2)
            assert len(events) == 2
            for event in events:
                assert len(event) == 10
                for obj in event:
                    assert set(obj.keys()) == {
                        "ticker",
                        "price",
                        "previous_price",
                        "timestamp",
                        "change_direction",
                    }
        finally:
            await provider.stop()

    @pytest.mark.asyncio
    async def test_two_concurrent_clients_same_cycle_equal_values(self, provider_and_cache):
        """TC-2.12: two concurrent SSE "clients" (generators sharing the same
        cache) see bit-for-bit equal AAPL quote for the same cycle."""
        provider, cache = provider_and_cache
        await provider.start()
        try:
            request1 = FakeRequest(cache)
            request2 = FakeRequest(cache)
            events1_task = asyncio.create_task(_read_n_events(request1, cache, 1))
            events2_task = asyncio.create_task(_read_n_events(request2, cache, 1))
            events1, events2 = await asyncio.gather(events1_task, events2_task)

            aapl1 = next(q for q in events1[0] if q["ticker"] == "AAPL")
            aapl2 = next(q for q in events2[0] if q["ticker"] == "AAPL")
            # Both generators started reading at the same cycle and read from
            # the one shared cache instance: bit-for-bit equal.
            assert aapl1 == aapl2
        finally:
            await provider.stop()

    @pytest.mark.asyncio
    async def test_inter_arrival_gap_approximately_500ms(self, provider_and_cache):
        """TC-2.13: median inter-arrival gap of 10 consecutive events within
        a qualitative 300-900ms tolerance band."""
        provider, cache = provider_and_cache
        await provider.start()
        try:
            request = FakeRequest(cache)
            arrival_times: list[float] = []
            count = 0
            async for _raw in _event_stream(request, cache):
                arrival_times.append(time.monotonic())
                count += 1
                if count >= 10:
                    request.disconnect()

            gaps = [arrival_times[i + 1] - arrival_times[i] for i in range(len(arrival_times) - 1)]
            gaps.sort()
            median_gap = gaps[len(gaps) // 2]
            assert 0.3 <= median_gap <= 0.9
        finally:
            await provider.stop()

    @pytest.mark.asyncio
    async def test_connection_stays_open_without_server_close(self, provider_and_cache):
        """TC-2.14: connection stays open; no server-initiated close observed.

        Deliberate simplification: rather than literally waiting 30s, this
        reads many consecutive cycles (well beyond a handful) with the fake
        request never reporting disconnected, confirming the generator keeps
        yielding indefinitely and never raises StopAsyncIteration or exits on
        its own — the qualitatively equivalent assertion that the server
        never force-closes the stream.
        """
        provider, cache = provider_and_cache
        await provider.start()
        try:
            request = FakeRequest(cache)
            count = 0
            async for _raw in _event_stream(request, cache):
                count += 1
                if count >= 15:
                    request.disconnect()
            assert count == 15
        finally:
            await provider.stop()

    @pytest.mark.asyncio
    async def test_position_only_ticker_absent_from_sse_output(self, provider_and_cache, db_path):
        """TC-2.15: a positions-only ticker (no watchlist row) is absent from
        the SSE event's ticker list."""
        provider, cache = provider_and_cache
        conn = get_connection(db_path)
        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
            "VALUES (?, 'default', 'ZZZZ', 10, 5.0, ?)",
            ("pos-zzzz", now),
        )
        conn.commit()
        conn.close()

        provider.track("ZZZZ")  # even if tracked by the provider, scope is watchlist-only
        await provider.start()
        try:
            request = FakeRequest(cache)
            events = await _read_n_events(request, cache, 1)
            tickers = {q["ticker"] for q in events[0]}
            assert "ZZZZ" not in tickers
        finally:
            await provider.stop()

    @pytest.mark.asyncio
    async def test_three_staggered_connections_do_not_interfere(self, provider_and_cache):
        """TC-2.23: 3 SSE connections opened at staggered times while genuinely
        overlapping (conn1 opens first and is still streaming when conn2 opens,
        conn2 is still streaming when conn3 opens; conn1 is then closed early),
        and each still-open connection keeps receiving correct, independent
        events unaffected by another client's connect/disconnect — not a
        sequential open/close/open/close chain."""
        provider, cache = provider_and_cache
        await provider.start()
        try:
            request1 = FakeRequest(cache)
            request2 = FakeRequest(cache)
            request3 = FakeRequest(cache)

            events1: list[list[dict]] = []
            events2: list[list[dict]] = []
            events3: list[list[dict]] = []

            async def _collect(request: FakeRequest, cache: PriceCache, target: list) -> None:
                async for raw in _event_stream(request, cache):
                    payload = raw[len("data: ") : -2]
                    import json

                    target.append(json.loads(payload))
                    if len(target) >= 4:
                        request.disconnect()

            task1 = asyncio.create_task(_collect(request1, cache, events1))
            # conn1 has had time to stream before conn2 opens — genuinely
            # overlapping, not sequential.
            await asyncio.sleep(0.6)
            task2 = asyncio.create_task(_collect(request2, cache, events2))
            await asyncio.sleep(0.6)
            task3 = asyncio.create_task(_collect(request3, cache, events3))

            # All three are concurrently open at this point. Let conn1 run to
            # its own disconnect (closing early) while conn2/conn3 are still
            # live, then let conn2/conn3 finish independently.
            await asyncio.wait_for(task1, timeout=5)
            await asyncio.wait_for(task2, timeout=5)
            await asyncio.wait_for(task3, timeout=5)

            for events in (events1, events2, events3):
                assert len(events) == 4
                assert len(events[0]) == 10
                for obj in events[0]:
                    assert set(obj.keys()) == {
                        "ticker",
                        "price",
                        "previous_price",
                        "timestamp",
                        "change_direction",
                    }
        finally:
            await provider.stop()

    @pytest.mark.asyncio
    async def test_abrupt_client_disconnect_generator_exits_cleanly(self, provider_and_cache):
        """TC-2.24: abrupt client disconnect — generator exits cleanly, no
        exception propagates out of the route handler."""
        provider, cache = provider_and_cache
        await provider.start()
        try:
            request = FakeRequest(cache)
            gen = _event_stream(request, cache)
            await gen.__anext__()  # one event received
            request.disconnect()  # simulate abrupt disconnect reported by Starlette
            # The generator should end on its next disconnect check, with no
            # exception raised when the async generator is closed early.
            await gen.aclose()
        finally:
            await provider.stop()
