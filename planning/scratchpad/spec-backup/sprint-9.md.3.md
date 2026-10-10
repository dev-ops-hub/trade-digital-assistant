# Spec: Sprint 9 — Docker Packaging & Deploy Scripts

**Track:** default  **Stories:** US-22, US-23, US-24, US-25  **Status:** draft
**Sources:** `planning/product-req-document(PRD).md` §5 EP-5, §6 FR-30..FR-33, §6 NFR-5, NFR-9, ADR-002, ADR-004, ADR-005; `planning/sprint.md` Sprint 9; `agent-docs/idea.md` §3, §8, §11; constitution v1.0.0
**Depends on:** Sprint 1 (single-stage Dockerfile skeleton this sprint replaces, `GET /api/health`, lazy DB init, `DB_PATH`, `frontend/` with `output: 'export'`); Sprints 3/4/7 (routers registered in `app/main.py`); Sprints 5/6/8 (frontend components, `lightweight-charts`; `npm run build` produces `frontend/out/`)
**Touches:** `Dockerfile`, `scripts/**`

<!-- Status is "ready" only when section 9 has no open Q or C. -->

## 1. User scenarios

**Primary flow — a trader on a fresh machine.** The trader has Docker installed and a `.env` file in the project root. They run one start script (`scripts/start_mac.sh` on macOS/Linux, `scripts/start_windows.ps1` on Windows). The script builds the image, starts the single container with port 8000 and the `./db` bind mount, and prints `http://localhost:8000`. They open that URL and see the full app (frontend and API from one origin). Their database file appears under `./db/` on the host, where they can open, back up or delete it.

**Alternate — re-run.** Running the start script again does not error and does not rebuild an image that already exists. Passing `--build` forces a rebuild.

**Alternate — stop and restart.** The trader runs the stop script. The container is removed; `./db/` and its contents are untouched. Starting again shows the same portfolio, watchlist and history.

**Alternate — hosting platform.** A platform probes `GET /api/health` on the packaged container, with no credentials, to confirm the app is alive.

**Alternate — repeated invocation.** Running start twice, or stop twice (or stop with nothing running), succeeds without error.

## 2. Functional requirements

| ID | Requirement | Source |
|---|---|---|
| FR-9.1 | The `Dockerfile` MUST be a multi-stage build (Node 20 slim stage, then Python 3.12 slim stage) that fully replaces Sprint 1's single-stage skeleton, producing one image that runs as a single container on port 8000 | PRD FR-30; US-22/1; Constitution Technical Constraints |
| FR-9.2 | A single start-script invocation MUST launch the app (build if needed, run container) with no manual Docker flag assembly by the user | PRD §5 US-22; ADR-004 |
| FR-9.3 | The container MUST be run with the bind mount `<project>/db:/app/db`, never a named volume | PRD FR-30; US-23/1; Constitution Technical Constraints |
| FR-9.4 | Against the packaged image, with no existing `db/trade-digital-assistant.db`, the backend MUST lazily create the schema and seed defaults (one profile with `cash_balance=10000.0`, ten watchlist rows) and MUST NOT re-seed or overwrite an existing file on restart | PRD FR-31; US-23/2 |
| FR-9.5 | `GET /api/health` MUST return a success status (Sprint 1: `200 {"status": "ok"}`) with no authentication, from the packaged container, served by the same single process that serves static assets and all `/api/*` routes | PRD FR-33; US-24/1, US-24/2; PRD NFR-10 |
| FR-9.6 | Start and stop scripts, on both macOS/Linux and Windows, MUST be idempotent and use the bind-mount form | PRD FR-32; US-25/3 |
| FR-9.7 | The stop scripts MUST remove the container and MUST NOT delete or modify `db/` or its contents | PRD FR-32; US-25/1 |
| FR-9.8 | The Node stage MUST install frontend dependencies and run `npm run build` in `frontend/`, and the Python stage MUST contain the resulting `frontend/out/` static export, with no Node runtime or Next.js server in the final image | idea.md §11; ADR-002 |
| FR-9.9 | The Python stage MUST install uv and run `uv sync --frozen` against `backend/` (committed `uv.lock`) at build time, and the container command MUST use `uv run --no-sync` (D5) so the container needs no network at start, and MUST start exactly one uvicorn process serving `app.main:app` on `0.0.0.0:8000` | idea.md §11; ADR-005; Sprint 1 §3.5; D5 |
| FR-9.10 | The packaged app MUST serve `frontend/out/` at `/` and keep every `/api/*` route (including `GET /api/health` and the SSE stream) reachable, from the same origin and port | PRD FR-30; ADR-002; C1 |
| FR-9.11 | The start script MUST build the image only when it does not already exist or when `--build` is passed (`-Build` on Windows, A3), and MUST NOT rebuild on a plain re-run. With `--build` it MUST build exactly once and then replace any running or stopped container so the container runs from the newly built image | US-22/3, US-22/4; idea.md §11 |
| FR-9.12 | The start script MUST pass the project-root `.env` to the container with `--env-file` so `OPENROUTER_API_KEY`, `MASSIVE_API_KEY`, `LLM_MOCK` and `MASSIVE_TIER` reach the backend, and MUST NOT bake any of them into the image | idea.md §5, §11; PRD NFR-9 |
| FR-9.13 | On success the start script MUST print the access URL `http://localhost:8000` | US-22/2; idea.md §11 |
| FR-9.14 | The Windows scripts (`scripts/start_windows.ps1`, `scripts/stop_windows.ps1`) MUST have behavioural parity with the macOS/Linux scripts (`scripts/start_mac.sh`, `scripts/stop_mac.sh`): build-if-needed, bind mount, port mapping, URL print, idempotence | US-25/2; idea.md §11 |
| FR-9.15 | If the start script is run without `--build` while the container is already running, it MUST exit 0 without starting a second container and print the URL; with `--build` the running container is replaced after the build (FR-9.11). If a stopped container with the same name exists, it MUST be replaced | US-22/3; A2 |
| FR-9.16 | If the stop script is run when no container exists, it MUST exit 0 without error | US-25/3; idea.md §11 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-9.1 | The system MUST run from a single image on a single port with no external service dependency beyond OpenRouter and the optional Massive API; no docker-compose is required to run it | PRD NFR-9; ADR-004 |
| NFR-9.2 | SQLite state MUST persist across stop/start performed with the scripts; the scripts MUST NOT use `docker rm -v`, `docker volume rm` or `docker system prune`, so no data path is ever removed | PRD NFR-5; Constitution Principle IV; US-23/3 |

**Success criteria:**
- From a clean checkout with Docker and a `.env`, one script run gives a working app at `http://localhost:8000` with no further manual step.
- A second run completes without error and without a rebuild; `--build` rebuilds.
- After stop then start, data created before stop is still present, and `db/trade-digital-assistant.db` is openable on the host.
- `GET /api/health` returns success from the packaged container without credentials.
- The same behaviours hold for the Windows scripts.

## 3. Interfaces and data

**Files created or changed (all inside Touches):**

```
Dockerfile               # replaced: two stages
scripts/start_mac.sh     # start_mac.sh [--build]
scripts/stop_mac.sh
scripts/start_windows.ps1   # start_windows.ps1 [-Build]
scripts/stop_windows.ps1
scripts/tests/           # test files for this sprint (D3)
```

**Dockerfile shape (D1):**

```dockerfile
FROM node:20-slim AS frontend
WORKDIR /build/frontend
COPY frontend/package*.json ./
RUN npm ci          # D1: npm install if no lockfile exists (verify against frontend/)
COPY frontend/ ./
RUN npm run build   # -> /build/frontend/out

FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY backend/ /app/backend/
RUN cd /app/backend && uv sync --frozen
COPY --from=frontend /build/frontend/out /app/static    # idea.md §11 "static/" directory; final path depends on C1
EXPOSE 8000
CMD ["uv", "run", "--no-sync", "--project", "/app/backend", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "/app/backend"]
```

The `CMD` is carried over from Sprint 1 §3.5 with `--no-sync` added (D5): dependencies are installed at build time, so starting the container needs no network. The static destination path is a placeholder until C1 is answered. Without a root `.dockerignore` (Q1) `COPY frontend/` can overwrite the container's `node_modules` with host binaries and `COPY backend/` can pull a host `.venv`.

**Script contract (macOS/Linux; Windows is the same in PowerShell, A3):**

- Image name `trade-digital-assistant`, container name `trade-digital-assistant`, host port 8000 (A2).
- `start`: resolve the project root from the script location (so it runs from any cwd); create `db/` if missing; if `--build` or image absent, run `docker build -t trade-digital-assistant <root>` exactly once; then, without `--build`, if the container is running print the URL and exit 0; with `--build`, `docker stop` and `docker rm` any running container so the new image is used; if a stopped container exists, `docker rm` it; `docker run -d --name trade-digital-assistant -p 8000:8000 -v "<root>/db:/app/db" --env-file <root>/.env trade-digital-assistant`; print `http://localhost:8000`.
- `stop`: `docker stop` then `docker rm` of the container if it exists; never touches `db/`; exit 0 if absent.
- Exit non-zero with a one-line message if Docker is unavailable, or if `.env` is missing (A1).

**Environment variables (read by the backend, passed via `--env-file`):** `OPENROUTER_API_KEY`, `MASSIVE_API_KEY` (empty selects the simulator), `LLM_MOCK` (`true` or `false`), `MASSIVE_TIER` (Sprint 4, default `free`).

## 4. Acceptance criteria

| ID | Refines | Given / When / Then | Covers |
|---|---|---|---|
| AC-9.1 | US-22/1 | Given the repo at the end of this sprint, when the `Dockerfile` is inspected, then it has a `node:20-slim` stage that runs `npm run build` and a final `python:3.12-slim` stage with `COPY --from=` the Node stage, and no single-stage Python-only skeleton remains | FR-9.1, FR-9.8, FR-9.9 |
| AC-9.2 | US-22/2 | Given a machine with no image and an existing `.env`, when `scripts/start_mac.sh` is run, then the image is built, the container starts with `-p 8000:8000` and `-v <root>/db:/app/db`, and the script prints `http://localhost:8000` | FR-9.2, FR-9.3, FR-9.11, FR-9.12, FR-9.13 |
| AC-9.3 | US-22/3 | Given the container is already running, when `scripts/start_mac.sh` is run again, then it exits 0, no second container exists, and the image was not rebuilt | FR-9.11, FR-9.15 |
| AC-9.4 | US-22/4 | Given the image exists, when `scripts/start_mac.sh --build` is run, then the image is rebuilt and the container runs from it | FR-9.11 |
| AC-9.5 | US-23/1 | Given the container started by a start script, when `docker inspect` is read, then `/app/db` is a `bind` mount whose source is `<root>/db`, and no named volume is attached | FR-9.3 |
| AC-9.6 | US-23/2 | Given an empty `db/`, when the packaged container starts, then `db/trade-digital-assistant.db` exists with one profile (`cash_balance=10000.0`) and ten watchlist rows; and given a populated file, when the container restarts, then the rows are unchanged | FR-9.4 |
| AC-9.7 | US-23/3 | Given a trade executed in the running container, when the stop script then the start script are run, then the trade, cash balance and position are still present | NFR-9.2, FR-9.7 |
| AC-9.8 | US-23/4 | Given the container is running or stopped, when the host opens `db/trade-digital-assistant.db` with the `sqlite3` CLI, then the tables can be queried | FR-9.3, FR-9.4 |
| AC-9.9 | US-24/1 | Given the packaged container is running, when a client sends `GET http://localhost:8000/api/health`, then the response is `200`; and `GET /` returns the frontend `index.html` from the same port and process | FR-9.5, FR-9.10 |
| AC-9.10 | US-24/2 | Given the packaged container, when `GET /api/health` is sent with no credentials or headers beyond defaults, then the response is `200` | FR-9.5 |
| AC-9.11 | US-25/1 | Given a running container and a populated `db/`, when `scripts/stop_mac.sh` is run, then the container no longer exists and every file in `db/` is byte-identical to before | FR-9.7, NFR-9.2 |
| AC-9.12 | US-25/2 | Given the Windows scripts, when their content is compared with the macOS/Linux scripts, then they perform the same steps: build-if-absent or `-Build`, `-p 8000:8000`, `db:/app/db` bind mount, `--env-file`, URL print | FR-9.14, FR-9.6, FR-9.12 |
| AC-9.13 | US-25/3 | Given any state, when start is run twice in a row and stop is run twice in a row (including with no container), then every invocation exits 0 | FR-9.6, FR-9.15, FR-9.16 |

## 5. Edge cases

| ID | Category | Condition | Expected behaviour | Source |
|---|---|---|---|---|
| EC-9.1 | Missing input | `.env` file absent at start | Script exits non-zero with a one-line message naming `.env`; no container started | A1; FR-9.12 |
| EC-9.2 | Dependency failure | Docker not installed or daemon not running | Start and stop print a one-line error and exit non-zero (stop with nothing to stop on a healthy Docker still exits 0) | A1; FR-9.2 |
| EC-9.3 | State consistency | `db/` directory does not exist on first run | Start creates `db/` before `docker run` so the bind mount is a host folder, not a root-created one | FR-9.3 |
| EC-9.4 | State consistency | A stopped container named `trade-digital-assistant` exists | Start removes it and runs a fresh one | FR-9.15; A2 |
| EC-9.5 | Concurrency | Port 8000 already used by another process | `docker run` fails; script surfaces Docker's error and exits non-zero; no `db/` change | FR-9.2; A1 |
| EC-9.6 | Environment | Script run from a directory other than the project root | Script resolves the root from its own location and behaves the same | FR-9.2 |
| EC-9.7 | Input boundary | `MASSIVE_API_KEY` empty in `.env` | Container starts with the simulator; health returns 200 | PRD FR-1; FR-9.12 |
| EC-9.8 | State consistency | Stop run while the app is mid-write | Committed SQLite transactions are durable; no partial trade is visible after restart | NFR-9.2; Constitution Principle IV |
| EC-9.9 | Input boundary | `--build` passed when no image exists | Image is built once, not twice | FR-9.11 |

## 6. Test cases

| ID | Type | File | Input / steps | Expected | Covers |
|---|---|---|---|---|---|
| TC-9.1 | unit | `scripts/tests/test_dockerfile.py` | Parse `Dockerfile` text | Two `FROM` lines: `node:20-slim` and `python:3.12-slim`; one `COPY --from=`; contains `npm run build` and `uv sync --frozen`; final stage has no `node` base | AC-9.1, FR-9.1, FR-9.8, FR-9.9 |
| TC-9.2 | integration | `scripts/tests/test_scripts_docker.py` (needs Docker) | With a temp copy of `.env` (`LLM_MOCK=true`), run `scripts/start_mac.sh` on a machine with no image | Exit 0; stdout contains `http://localhost:8000`; `docker ps` lists `trade-digital-assistant` with `0.0.0.0:8000->8000` | AC-9.2, FR-9.2, FR-9.11, FR-9.13 |
| TC-9.3 | integration | `scripts/tests/test_scripts_docker.py` | Run `start_mac.sh` twice; capture `docker images -q` id before and after, and `docker ps -q` count | Second run exit 0; same image id; exactly one container | AC-9.3, FR-9.15 |
| TC-9.4 | integration | `scripts/tests/test_scripts_docker.py` | With the image present and the container running, run `start_mac.sh --build`; then read `docker inspect -f '{{.Image}}' trade-digital-assistant` and `docker image inspect -f '{{.Id}}' trade-digital-assistant` | Exit 0; build output present in stdout; exactly one container running; the container's image id equals the newly built image id | AC-9.4, FR-9.11, FR-9.15 |
| TC-9.5 | integration | `scripts/tests/test_scripts_docker.py` | `docker inspect -f '{{json .Mounts}}' trade-digital-assistant` | One entry `Type":"bind"`, `Destination":"/app/db"`, source ends `/db`; no `volume` type | AC-9.5, FR-9.3 |
| TC-9.6 | integration | `scripts/tests/test_scripts_docker.py` | Empty `db/`; start; then `sqlite3 db/trade-digital-assistant.db "select count(*) from watchlist; select cash_balance from users_profile"`; restart and re-query | `10` and `10000.0`; unchanged after restart | AC-9.6, AC-9.8, FR-9.4 |
| TC-9.7 | integration | `scripts/tests/test_scripts_docker.py` | Start; `POST /api/portfolio/trade` buying 1 AAPL (route per Sprint 3 spec); stop; start; `GET /api/portfolio` | Position AAPL quantity 1 and reduced cash present after restart | AC-9.7, NFR-9.2 |
| TC-9.8 | integration | `scripts/tests/test_scripts_docker.py` | Start; `curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/health` and same for `/` | `200` and `200`; `GET /api/health` body `{"status":"ok"}` | AC-9.9, AC-9.10, FR-9.5, FR-9.10 |
| TC-9.9 | integration | `scripts/tests/test_scripts_docker.py` | Hash every file in `db/`; run `stop_mac.sh`; hash again; `docker ps -a -q -f name=trade-digital-assistant` | Hashes identical; container list empty | AC-9.11, FR-9.7 |
| TC-9.10 | integration | `scripts/tests/test_scripts_docker.py` | Run `stop_mac.sh` twice, then `start_mac.sh` twice | All four exit 0 | AC-9.13, FR-9.6, FR-9.16 |
| TC-9.11 | unit | `scripts/tests/test_script_contents.py` | Read the four script files | No occurrence of `docker rm -v`, `volume rm`, `system prune`, `-v trade` named-volume form; mac and Windows scripts both contain `8000:8000`, `/app/db`, `--env-file`, `trade-digital-assistant` and a build flag | AC-9.12, FR-9.14, FR-9.12, NFR-9.2, FR-9.3 |
| TC-9.12 | integration | `scripts/tests/test_scripts_docker.py` | Run `start_mac.sh` with `.env` absent (temp project copy) | Non-zero exit; stderr names `.env`; no container | EC-9.1 |
| TC-9.13 | integration | `scripts/tests/test_scripts_docker.py` | Delete `db/`; run `start_mac.sh` from `/` as cwd with `docker` wrapped by the TC-9.25 shim extended with one extra behaviour (it needs this to record the state), which on a `docker run` call records whether the project `db/` directory exists at that moment | Exit 0; the shim recorded `db/` as existing when `docker run` was invoked (so the script created it, not Docker); the script worked from `/` as cwd; app serves health. Ownership of files inside `db/` is not asserted (A5) | EC-9.3, EC-9.6 |
| TC-9.14 | integration | `scripts/tests/test_scripts_docker.py` | Create a stopped container named `trade-digital-assistant`; run `start_mac.sh` | Exit 0; one running container | EC-9.4 |
| TC-9.15 | integration | `scripts/tests/test_scripts_docker.py` | Occupy host port 8000 with `python3 -m http.server 8000`; run `start_mac.sh` | Non-zero exit; `db/` unchanged | EC-9.5 |
| TC-9.16 | integration | `scripts/tests/test_scripts_docker.py` | `.env` with `MASSIVE_API_KEY=` empty and `LLM_MOCK=true`; start; call `/api/health` | `200` | EC-9.7 |
| TC-9.17 | integration | `scripts/tests/test_scripts_docker.py` | Run both `start_mac.sh` and `stop_mac.sh` with `DOCKER_HOST` pointed at an unreachable socket | Each script: non-zero exit; one-line error | EC-9.2 |
| TC-9.18 | integration | `scripts/tests/test_scripts_docker.py` | Start; insert a trade via API; `docker stop` immediately; restart; read portfolio | Trade fully present or fully absent, cash and positions consistent | EC-9.8, NFR-9.2 |
| TC-9.19 | integration | `scripts/tests/test_scripts_docker.py` | `docker run --rm trade-digital-assistant sh -c 'which node'` and, separately, `... sh -c 'which npm'` | Both commands exit non-zero, nothing found | FR-9.8 |
| TC-9.20 | integration | `scripts/tests/test_scripts_docker.py` | `docker history`/`docker image inspect` env of the image after build with a `.env` containing `OPENROUTER_API_KEY=sk-test-123` | The string `sk-test-123` is absent from image config and history | FR-9.12 |
| TC-9.21 | integration | `scripts/tests/test_scripts_docker.py` | Start; `curl -N http://localhost:8000/api/stream/prices` for 3 seconds | `Content-Type: text/event-stream` and at least one `data:` line | FR-9.10 |
| TC-9.22 | unit | `scripts/tests/test_script_contents.py` | Statically parse both pairs of scripts for the cases: running container, stopped container, no container | Both platforms contain the same three branches (skip/replace/create for start, remove-if-exists for stop), and both contain the same replace-on-build branch (`--build` in the shell script, `-Build` in the PowerShell script, each followed by a stop/remove of the running container) | FR-9.15, FR-9.16, FR-9.14, FR-9.11 |
| TC-9.23 | unit | `scripts/tests/test_script_contents.py` | Scan the four scripts and the Dockerfile for the text `docker-compose` | Zero matches in any of them | NFR-9.1, FR-9.1 |
| TC-9.24 | unit | `scripts/tests/test_script_contents.py` | Windows scripts: if `pwsh` is installed, run `pwsh -NoProfile -Command "[System.Management.Automation.Language.Parser]::ParseFile('scripts/start_windows.ps1',[ref]$null,[ref]$e)"` and the same for stop; otherwise skip | No parse errors | FR-9.6, FR-9.14 |
| TC-9.25 | integration | `scripts/tests/test_scripts_docker.py` | With no image, run `start_mac.sh --build` with `docker` wrapped by a counting shim on `PATH`; count `docker build` invocations | Exit 0; exactly one `docker build`; container running | EC-9.9, FR-9.11 |
| TC-9.26 | integration | `scripts/tests/test_scripts_docker.py` | Start; run `docker top trade-digital-assistant` and count rows whose command contains `uvicorn` (as Sprint 1 AC-1.18) | Exactly one uvicorn process | FR-9.9 |
| TC-9.27 | integration | `scripts/tests/test_scripts_docker.py` | Start the container with network disabled (`docker run --network none` using the built image, same CMD, with the `db/` bind mount and no `--env-file`, so no API keys are needed) and poll `/api/health` via `docker exec <container> python -c "import urllib.request; print(urllib.request.urlopen('http://localhost:8000/api/health').status)"` (the `python:3.12-slim` image has no curl) | Health returns `200`; no dependency download is attempted at start | FR-9.9 |

## 7. Constitution and non-functional checks

| Principle / NFR | How this sprint meets it | Verified by |
|---|---|---|
| I. Fixed v1 Scope | Only PRD EP-5 items; no compose, no hosted deploy, no browser auto-open (idea.md "optionally") | review check; A4 |
| II. One Shared Validation Path | Not touched; packaging adds no trade or watchlist route | review check |
| III. Simulated Money | The disclaimer ships in the frontend built into the image (Sprint 6); packaging adds no copy | TC-9.8 (index served) |
| IV. Data Integrity | Bind mount; scripts never delete `db/`; no `docker rm -v` | TC-9.7, TC-9.9, TC-9.11, TC-9.18 |
| V. Single-User Simplicity | No auth added to health or app; one container | TC-9.8 |
| VI. Test-Gated Delivery | Packaging checks run against the real image | TC-9.1 to TC-9.27 |
| NFR-9.1 | One image, port 8000, no compose | TC-9.2, TC-9.23 |
| NFR-9.2 | Durable across stop/start | TC-9.7, TC-9.18 |

## 8. Out of scope

- Serving the static export from FastAPI, if no sprint owns it (see C1; `app/main.py` is not in Sprint 9 Touches)
- `docker-compose.yml` convenience wrapper (idea.md lists it as optional; not in Touches)
- A root `.dockerignore`: not in Touches today; included only if the user answers Q1 yes (it is then added to Touches and to section 3)
- `test/docker-compose.test.yml` and Playwright E2E against the container (Sprint 10)
- Full restart-durability proof as an E2E story (Sprint 10, US-33)
- Optional cloud deployment (idea.md §11; PRD §9 v2)
- Automatic browser opening by the start script (A4)
- Any new API route; `GET /api/health` is Sprint 1's

## 9. Open items

- **C1** CONFLICT PRD FR-30 and idea.md §11 say FastAPI serves the Next.js static export and all `/api/*` routes from one process, and FR-9.10 needs that. But no spec owns it: Sprint 1 NFR-1.4 limits `app/main.py` to `GET /api/health`, Sprints 3/4/7 may each add only one `include_router` line, Sprint 2 owns the rest of the file, and Sprint 9 Touches (`Dockerfile`, `scripts/**`) excludes `app/main.py` (searched the specs of Sprints 1-8: none adds a static-files mount; Sprint 1 NFR-1.4/AC-1.4 limit `app/main.py` to `/api/health`, Sprint 2 section 3.6 only edits the lifespan, Sprints 3/4/7 add one `include_router` line each, Sprints 5 and 6 only assume FastAPI serves the export). Which sprint adds the static mount (for example `StaticFiles(directory=..., html=True)` mounted last, after all routers, at `/`)? Whoever adds it must handle two knock-on effects: (1) an unconditional root mount adds a route and breaks Sprint 1 TC-1.3 ("exactly `/api/health`") unless that test is updated; (2) Starlette `StaticFiles` raises at startup if the directory is missing, so every backend pytest and dev run without a built `frontend/out` would break unless the mount is conditional on the directory existing. Options: widen Sprint 9 Touches to allow that one edit in `app/main.py`, or assign it to another sprint.
- **Q1** QUESTION (P1, USER) May Sprint 9 Touches include a root `.dockerignore` excluding `node_modules`, `.next`, `.venv`, `__pycache__` and `db/`? Without it, `COPY frontend/ ./` after `npm ci` overwrites the container's `node_modules` with host binaries, and `COPY backend/` pulls a host `.venv` (and `db/` into the build context). Default if no answer: not added, and the Dockerfile may break on hosts with a local `node_modules` or `.venv`.
- **A1** ASSUMPTION Scripts exit non-zero with a one-line message when Docker is unavailable, `.env` is missing, or the port is in use — because idea.md §11 mandates `--env-file .env` and `docker run` fails otherwise and the PRD names no behaviour; if wrong, `.env` becomes optional and the script omits `--env-file`.
- **A2** ASSUMPTION Image and container are both named `trade-digital-assistant`, host port 8000, running as `-d`, and an already-running container is left alone — because idea.md §11 uses the image name `trade-digital-assistant` and the PRD names no container name; if wrong, rename the constant in the four scripts and tests.
- **A3** ASSUMPTION The macOS/Linux flag is `--build` (idea.md) and the Windows equivalent is `-Build` — because PowerShell convention uses single-dash parameters; if wrong, accept `--build` there.
- **A4** ASSUMPTION The scripts do not open the browser — because idea.md says "Optionally opens the browser", the PRD and plan do not require it, and Constitution I forbids adding behaviour without a source; if wrong, add an `open`/`xdg-open`/`Start-Process` line.
- **A5** ASSUMPTION File ownership of `db/` on Linux: the container runs as root, so the SQLite file it creates in the bind mount is root-owned on a native Linux host; the target is Docker Desktop on macOS/Windows where ownership maps to the user, and no `--user` flag is passed — because the PRD names no Linux requirement; if wrong, add `--user $(id -u):$(id -g)` to `docker run` and assert ownership in TC-9.13.
- **A6** ASSUMPTION Windows behaviour is verified statically only (substring and parse checks in TC-9.11, TC-9.22, TC-9.24), not by running PowerShell against Docker, because the test environment is macOS/Linux; if wrong, add a Windows CI run.
- **D1** DECISION The Node stage uses `npm ci` if a `package-lock.json` exists, else `npm install` — verify against `frontend/` and follow the code; rationale: reproducible builds.
- **D2** DECISION The static export is copied to `/app/static` (idea.md §11 wording); the final path is set when C1 is answered.
- **D3** DECISION Tests for this sprint live in `scripts/tests/` (inside `scripts/**`) as Python files run with pytest; Docker-dependent tests are marked slow/requires Docker, following Sprint 1 TC-1.18.
- **D4** DECISION Scripts resolve the project root from their own path, and use `docker image inspect` to decide whether an image exists — rationale: works from any cwd and needs no state file.
- **D5** DECISION The container `CMD` uses `uv run --no-sync` — rationale: dependencies are installed at build time by `uv sync --frozen`, so the container needs no network access to start (TC-9.27).

## 10. Coverage

`python3 .claude/agents/technical-product-manager/skills/tracing-spec-coverage/scripts/check_spec.py planning/specs/sprint-9.md --plan planning/sprint.md --sprint 9` -> `OK`. Status stays `draft` because C1 and Q1 are open.
