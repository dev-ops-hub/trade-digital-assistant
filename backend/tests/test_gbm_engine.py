"""TC-2.7, TC-2.8, TC-2.9, TC-2.10: GBM engine math tests."""
from __future__ import annotations

import math
import random
import statistics

from market_data.simulator.engine import PRICE_FLOOR, maybe_event_jump, step_price
from market_data.simulator.params import SECTOR_GROUPS, TickerParams

_DT = 0.5 / (365 * 24 * 60 * 60)


class TestStepPriceProperty:
    def test_never_non_positive_across_randomized_trials(self):
        """TC-2.7: step_price never returns a non-positive value, 10k randomized trials."""
        rng = random.Random(42)
        for _ in range(10_000):
            current_price = rng.uniform(0.01, 1000)
            drift = rng.uniform(-1.0, 1.0)
            volatility = rng.uniform(0.0, 3.0)
            params = TickerParams(seed_price=current_price, drift=drift, volatility=volatility)
            dt = rng.uniform(1e-9, 1.0)
            sector_shock = rng.uniform(-5, 5)
            idiosyncratic_shock = rng.uniform(-5, 5)
            result = step_price(current_price, params, dt, sector_shock, idiosyncratic_shock)
            assert result > 0
            assert result >= PRICE_FLOOR


class TestVolatilityOrdering:
    def test_higher_volatility_higher_log_return_stddev(self):
        """TC-2.8: TSLA-like volatility produces measurably larger log-return
        std dev than JPM-like volatility, same dt/shocks across trials."""
        rng = random.Random(7)
        current_price = 100.0

        high_vol_params = TickerParams(seed_price=current_price, drift=0.05, volatility=0.55)
        low_vol_params = TickerParams(seed_price=current_price, drift=0.06, volatility=0.20)

        high_returns = []
        low_returns = []
        for _ in range(1000):
            sector_shock = rng.gauss(0, 1)
            idio_shock = rng.gauss(0, 1)
            high_price = step_price(current_price, high_vol_params, _DT, sector_shock, idio_shock)
            low_price = step_price(current_price, low_vol_params, _DT, sector_shock, idio_shock)
            high_returns.append(math.log(high_price / current_price))
            low_returns.append(math.log(low_price / current_price))

        high_std = statistics.stdev(high_returns)
        low_std = statistics.stdev(low_returns)
        assert high_std > low_std


class TestSectorCorrelation:
    def test_same_sector_pair_agrees_more_than_cross_group_pair(self):
        """TC-2.9: same-sector pair's per-cycle move-sign agreement rate is
        higher than a cross-singleton-group pair's, across 500 cycles."""
        rng = random.Random(123)
        params_a = TickerParams(seed_price=100.0, drift=0.08, volatility=0.25)  # tech-like
        params_b = TickerParams(seed_price=100.0, drift=0.08, volatility=0.26)  # tech-like
        params_c = TickerParams(seed_price=250.0, drift=0.05, volatility=0.55)  # auto singleton
        params_d = TickerParams(seed_price=650.0, drift=0.09, volatility=0.35)  # media singleton

        assert "AAPL" in SECTOR_GROUPS["tech"] and "GOOGL" in SECTOR_GROUPS["tech"]
        assert SECTOR_GROUPS["auto"] != SECTOR_GROUPS["media"]

        same_sector_agree = 0
        cross_group_agree = 0
        n_cycles = 500
        price_a = price_b = params_a.seed_price
        price_b_val = params_b.seed_price
        price_c = params_c.seed_price
        price_d = params_d.seed_price

        for _ in range(n_cycles):
            tech_sector_shock = rng.gauss(0, 1)
            idio_a = rng.gauss(0, 1)
            idio_b = rng.gauss(0, 1)
            new_a = step_price(price_a, params_a, _DT, tech_sector_shock, idio_a)
            new_b = step_price(price_b_val, params_b, _DT, tech_sector_shock, idio_b)
            same_sign = (new_a - price_a) * (new_b - price_b_val) > 0
            if same_sign:
                same_sector_agree += 1
            price_a, price_b_val = new_a, new_b

            auto_shock = rng.gauss(0, 1)  # singleton "sector" shock, own group
            media_shock = rng.gauss(0, 1)  # independent singleton group
            idio_c = rng.gauss(0, 1)
            idio_d = rng.gauss(0, 1)
            new_c = step_price(price_c, params_c, _DT, auto_shock, idio_c)
            new_d = step_price(price_d, params_d, _DT, media_shock, idio_d)
            cross_same_sign = (new_c - price_c) * (new_d - price_d) > 0
            if cross_same_sign:
                cross_group_agree += 1
            price_c, price_d = new_c, new_d

        same_sector_rate = same_sector_agree / n_cycles
        cross_group_rate = cross_group_agree / n_cycles
        assert same_sector_rate > cross_group_rate


class TestEventJump:
    def test_approximately_two_percent_produce_jump_in_range(self):
        """TC-2.10: ~2% of 100k calls produce a 2-5% move; rest unchanged."""
        random.seed(99)
        price = 100.0
        jump_count = 0
        in_range_count = 0
        unchanged_count = 0
        n = 100_000
        for _ in range(n):
            result = maybe_event_jump(price, jump_probability=0.02)
            if result == price:
                unchanged_count += 1
            else:
                jump_count += 1
                pct_change = abs(result - price) / price
                if 0.02 - 1e-9 <= pct_change <= 0.05 + 1e-9:
                    in_range_count += 1

        jump_rate = jump_count / n
        assert 0.015 <= jump_rate <= 0.025
        assert in_range_count == jump_count
        assert unchanged_count == n - jump_count
