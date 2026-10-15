# Sprint 9 Test Report (test-engineer)

- sprint: 9
- track: default
- review_iteration: 1
- generated_at: 2026-10-15
- author: sprintkit-review board (test-engineer)

Constitution: v1.0.0 read. Principle VI applies (pytest for the shared snapshot/persistence path, Docker-backed script tests).

## Execution evidence (VERIFIED, run in review against a worktree of PR head be22f76)
- `cd backend && uv run pytest -q`: 256 passed (73.9 s).
- `cd backend && uv run pytest ../scripts/tests -q` with a live Docker daemon: 39 passed (70.6 s). Includes real image build, bind mount, durability, non-root, no-network start.
- Host was clean before the run (no `trade-digital-assistant` image or container, port 8000 free).

## Coverage matrix
Every spec TC-9.1..TC-9.47 has a test named with its ID (TC-9.46 is retired, no body, as the spec says). Files: scripts/tests/{test_dockerfile,test_script_contents,test_scripts_docker,test_static_mount}.py, backend/tests/test_snapshot_lifespan.py.
- Functional: build/run/idempotence/--build replace, bind mount, seed-once, trade durability, health + index same port, stop leaves db byte-identical, missing .env, port in use, Docker unreachable, stopped-container replacement.
- Non-functional: non-root + read-only code dirs, no node/npm in final image, secret not baked, no network at start, single uvicorn, .dockerignore effect, SSE served by container.
- Snapshot loop (D9): running at startup, ticks with no trade, clean cancel, one-task guarantee across routes and restarts, chat-only session, trade snapshot unchanged, init_db failure, tick failure, shutdown mid-tick, missing price.
- Sprint 1 test `test_single_stage_python_only` amended to expect 2 FROMs with python-only final stage: accepted by user decision, and the amended assertions still check the final stage has no node.

## Findings
- Non-blocker (known, cycle 2): TC-9.45 is weak. `seen_before` is read before the worker commits, so `n <= len(rows) <= n+1` passes whether the row was committed or not; it never proves the committed-or-absent property after the worker finishes. Also the worker thread is not joined, so it can outlive the TestClient exit and touch the temp DB during fixture teardown. Fix direction: after shutdown, wait for the worker to finish (second Event set after commit), then assert exactly n+1 rows, all non-null, integrity_check ok.
- Non-blocker: TC-9.31 baseline is `origin/main:backend/app/main.py`. It skips silently when `origin/main` is unreadable (shallow or detached CI) so the guard is vacuous there, and it will fail on any later legitimate edit of main.py until the baseline equals current. No later sprint touches main.py (Sprint 10 Touches excludes it), so no forward-looking blocker.
- Non-blocker (cosmetic): `pytest.mark.docker` is unregistered (2 PytestUnknownMarkWarning). Register it in pytest config.
- Non-blocker: Windows scripts verified statically only (A6, accepted in spec); TC-9.24 parse test skips without pwsh. Native-Linux `--user` path verified by shim only (A5).

Verdict: PASS_WITH_RISK (no blockers).

## Re-review (review_iteration: 3, commit 07b83f1, author: test-engineer)
- TC-9.45: PASS. Second Event (`committed`), worker thread joined, exact `len(rows) == n + 1`. 5 repeated runs green; full file 9 passed.
- `docker` marker registered in scripts/tests/conftest.py; scripts/tests 39 passed with unknown-marker warnings as errors.
- TC-9.31 origin/main skip: BACKLOG per user.
