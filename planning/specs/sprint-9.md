# Spec: Sprint 9 — Docker Packaging & Deploy Scripts

**Track:** default  **Stories:** US-22, US-23, US-24, US-25  **Status:** ready
**Sources:** `planning/product-req-document(PRD).md` §5 EP-5, §6 FR-30..FR-33, §6 NFR-5, NFR-9, ADR-002, ADR-004, ADR-005; `planning/sprint.md` Sprint 9; `agent-docs/idea.md` §3, §8, §11; constitution v1.0.0
**Depends on:** Sprint 1 (single-stage Dockerfile skeleton this sprint replaces, `GET /api/health`, lazy DB init, `DB_PATH`, `frontend/` with `output: 'export'`); Sprints 1/2/3/4/7 (each owns other lines of `app/main.py`: health route, lifespan, one `include_router` each; Sprint 9's mount is added after theirs); Sprints 5/6/8 (frontend components, `lightweight-charts`; `npm run build` produces `frontend/out/`)
**Touches:** `Dockerfile`, `scripts/**`, `.dockerignore`, `app/main.py` (exactly one edit: the conditional static mount, D6)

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
| FR-9.8 | The Node stage MUST install frontend dependencies and run `npm run build` in `frontend/`, and the Python stage MUST contain the resulting static export at `/app/frontend/out` (D2), with no Node runtime or Next.js server in the final image | idea.md §11; ADR-002 |
| FR-9.9 | The Python stage MUST install uv and run `uv sync --frozen` against `backend/` (committed `uv.lock`) at build time, and the container command MUST run `uvicorn` directly from the prebuilt venv on `PATH`, with no `uv run` (D5), so the container needs no network at start, and MUST start exactly one uvicorn process serving `app.main:app` on `0.0.0.0:8000` | idea.md §11; ADR-005; Sprint 1 §3.5; D5 |
| FR-9.10 | `app/main.py` MUST gain exactly one edit: `app.mount("/", StaticFiles(directory=<export dir>, html=True), name="static")`, registered LAST (after every router and route) and only when `<export dir>` exists, where `<export dir>` is `Path(__file__).resolve().parents[2] / "frontend" / "out"` (`/app/frontend/out` in the container, `<repo>/frontend/out` in dev). When it exists, `GET /` MUST return `index.html` and every `/api/*` route (including `GET /api/health` and the SSE stream) MUST stay reachable and unshadowed, same origin and port. When it is absent, the app MUST start normally, `GET /` MUST return 404 and `/api/health` MUST work. The edit MUST NOT change any other line of `app/main.py` | PRD FR-30; ADR-002; idea.md §11; D2, D6 |
| FR-9.11 | The start script MUST build the image only when it does not already exist or when `--build` is passed (`-Build` on Windows, A3), and MUST NOT rebuild on a plain re-run. With `--build` it MUST build exactly once and then replace any running or stopped container so the container runs from the newly built image | US-22/3, US-22/4; idea.md §11 |
| FR-9.12 | The start script MUST pass the project-root `.env` to the container with `--env-file` so `OPENROUTER_API_KEY`, `MASSIVE_API_KEY`, `LLM_MOCK` and `MASSIVE_TIER` reach the backend, and MUST NOT bake any of them into the image | idea.md §5, §11; PRD NFR-9 |
| FR-9.13 | On success the start script MUST print the access URL `http://localhost:8000` | US-22/2; idea.md §11 |
| FR-9.14 | The Windows scripts (`scripts/start_windows.ps1`, `scripts/stop_windows.ps1`) MUST have behavioural parity with the macOS/Linux scripts (`scripts/start_mac.sh`, `scripts/stop_mac.sh`): build-if-needed, bind mount, port mapping, URL print, idempotence | US-25/2; idea.md §11 |
| FR-9.15 | If the start script is run without `--build` while the container is already running, it MUST exit 0 without starting a second container and print the URL; with `--build` the running container is replaced after the build (FR-9.11). If a stopped container with the same name exists, it MUST be replaced | US-22/3; A2 |
| FR-9.16 | If the stop script is run when no container exists, it MUST exit 0 without error | US-25/3; idea.md §11 |
| FR-9.17 | A root `.dockerignore` MUST exclude `node_modules`, `.next`, `.venv` and `__pycache__` at any depth (recursive patterns `**/node_modules`, `**/.next`, `**/.venv`, `**/__pycache__`, because bare names match only at the build-context root) and MUST exclude only the root-level `db/` (the host database directory). It MUST NOT exclude `backend/db/`, which is the Python package from Sprint 1 §3.1 | D7; NFR-9.2; Sprint 1 §3.1 |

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
.dockerignore            # root; **/node_modules, **/.next, **/.venv, **/__pycache__, root-only db/ (D7)
app/main.py              # backend/app/main.py: one conditional StaticFiles mount, registered last (D6)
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
ARG APP_UID=1000
ARG APP_GID=1000
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    PATH="/app/backend/.venv/bin:${PATH}"
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY backend/ /app/backend/
RUN cd /app/backend && uv sync --frozen
COPY --from=frontend /build/frontend/out /app/frontend/out    # D2: resolves to Path(__file__).parents[2]/frontend/out; root-owned, read-only to app
RUN groupadd --gid "${APP_GID}" app \
    && useradd --uid "${APP_UID}" --gid "${APP_GID}" --no-create-home \
       --home-dir /nonexistent --shell /usr/sbin/nologin app \
    && mkdir -p /app/db && chown app:app /app/db      # D8: /app/db is the only writable path
USER app:app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "/app/backend"]
```

The non-root user, build args and direct-`uvicorn` `CMD` are carried over from Sprint 1 §3.5 (FR-1.10, FR-1.11, D8); the `CMD` replaces Sprint 1's `uv run` form (D5): dependencies are installed into the venv at build time and the venv is on `PATH`, so starting the container syncs nothing and needs no network or `HOME`. The static destination is `/app/frontend/out` (D2). The `.dockerignore` (D7) keeps `COPY frontend/` from overwriting the container's `node_modules` with host binaries and `COPY backend/` from pulling a host `.venv`.

Start-script behaviour (D8, under FR-9.2 and FR-9.3): the start scripts MUST create `db/` as the invoking user before `docker run` (never let Docker create it), and on Linux (`uname -s` = `Linux`) MUST pass `--user "$(id -u):$(id -g)"` to `docker run` so the container can write the bind mount at any host uid. On Docker Desktop (macOS) and on Windows (PowerShell) the scripts MUST NOT pass `--user`, because Docker Desktop maps bind-mount ownership. The image-side user setup falls under FR-9.1 and FR-9.9.

**`.dockerignore` content (D7):**

```
**/node_modules
**/.next
**/.venv
**/__pycache__
db/
```

Bare names match only at the build-context root, so the four tool directories use `**/` to also match `frontend/node_modules`, `backend/.venv` and nested `__pycache__`. `db/` stays root-only on purpose: `backend/db/` is a Python package (Sprint 1 §3.1) and must stay in the image.

**Static mount in `backend/app/main.py` (D6), the only Sprint 9 edit to the file, after all routers:**

```python
_STATIC = Path(__file__).resolve().parents[2] / "frontend" / "out"
if _STATIC.is_dir():
    app.mount("/", StaticFiles(directory=_STATIC, html=True), name="static")
```

**Script contract (macOS/Linux; Windows is the same in PowerShell, A3):**

- Image name `trade-digital-assistant`, container name `trade-digital-assistant`, host port 8000 (A2).
- `start`: resolve the project root from the script location (so it runs from any cwd); create `db/` if missing, as the invoking user (`mkdir -p`, before any `docker run`; D8); if `--build` or image absent, run `docker build -t trade-digital-assistant <root>` exactly once; then, without `--build`, if the container is running print the URL and exit 0; with `--build`, `docker stop` and `docker rm` any running container so the new image is used; if a stopped container exists, `docker rm` it; `docker run -d --name trade-digital-assistant -p 8000:8000 -v "<root>/db:/app/db" [--user "$(id -u):$(id -g)"] --env-file <root>/.env trade-digital-assistant`, where the bracketed flag is added by `start_mac.sh` only when `uname -s` is `Linux` (D8); `start_windows.ps1` never adds it, and Docker Desktop on macOS needs none; print `http://localhost:8000`.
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
| AC-9.9 | US-24/1 | Given the packaged container is running, when a client sends `GET http://localhost:8000/api/health`, then the response is `200`; and `GET /` returns the frontend `index.html` (HTTP 200, `text/html`) from the same port and process, and `/api/*` routes are not shadowed by the mount | FR-9.5, FR-9.10 |
| AC-9.10 | US-24/2 | Given the packaged container, when `GET /api/health` is sent with no credentials or headers beyond defaults, then the response is `200` | FR-9.5 |
| AC-9.11 | US-25/1 | Given a running container and a populated `db/`, when `scripts/stop_mac.sh` is run, then the container no longer exists and every file in `db/` is byte-identical to before | FR-9.7, NFR-9.2 |
| AC-9.12 | US-25/2 | Given the Windows scripts, when their content is compared with the macOS/Linux scripts, then they perform the same steps: build-if-absent or `-Build`, `-p 8000:8000`, `db:/app/db` bind mount, `--env-file`, URL print | FR-9.14, FR-9.6, FR-9.12 |
| AC-9.13 | US-25/3 | Given any state, when start is run twice in a row and stop is run twice in a row (including with no container), then every invocation exits 0 | FR-9.6, FR-9.15, FR-9.16 |
| AC-9.14 | US-24/1 | Given `frontend/out` does not exist, when the app is started (pytest `TestClient` or dev run), then it starts without error, `GET /` returns `404` and `GET /api/health` returns `200`, `app.routes` contains no `Mount` and no `/` route, and the route set equals the set registered before Sprint 9's mount; and given the directory exists, the only route added is the `/` mount | FR-9.10 |
| AC-9.15 | US-22/1 | Given `app/main.py` as it was before Sprint 9's commit, when this sprint's diff is read, then it contains only the conditional `StaticFiles` mount (import plus mount block) registered after all routers, and no other line changed | FR-9.10 |
| AC-9.16 | US-22/1 | Given the repo, when the root `.dockerignore` is read, then it lists `**/node_modules`, `**/.next`, `**/.venv`, `**/__pycache__` and `db/`, and does not exclude `backend/db`; and given a host with local `frontend/node_modules` and `backend/.venv`, when the image is built, then neither host directory's marker file is present in the Node build stage or in the final image, `backend/db` (the Python package) is present in the final image, and the host database file is not | FR-9.17 |
| AC-9.17 | US-22/1 hardening (user-approved) | Given the final image, when its config and a running container are inspected, then the image `USER` is `app:app`, the `Dockerfile` declares `ARG APP_UID=1000` and `ARG APP_GID=1000` and a direct `uvicorn` `CMD` (no `uv run`), the serving process uid is not `0`, `/app/backend` and `/app/frontend/out` are not writable by it, and `/app/db` is | FR-9.1, FR-9.9, FR-1.10, FR-1.11 |
| AC-9.18 | US-22/2 hardening (user-approved) | Given the start scripts, when `start_mac.sh` runs on a host where `uname -s` is `Linux`, then `db/` exists (created by the invoking user) when `docker run` is invoked and `docker run` receives `--user "$(id -u):$(id -g)"`; when `uname -s` is `Darwin`, then no `--user` is passed; and `start_windows.ps1` creates `db/` before `docker run` and passes no `--user` | FR-9.2, FR-9.3, FR-9.14 |

## 5. Edge cases

| ID | Category | Condition | Expected behaviour | Source |
|---|---|---|---|---|
| EC-9.1 | Missing input | `.env` file absent at start | Script exits non-zero with a one-line message naming `.env`; no container started | A1; FR-9.12 |
| EC-9.2 | Dependency failure | Docker not installed or daemon not running | Start and stop print a one-line error and exit non-zero (stop with nothing to stop on a healthy Docker still exits 0) | A1; FR-9.2 |
| EC-9.3 | State consistency | `db/` directory does not exist on first run | Start creates `db/` as the invoking user before `docker run` so the bind mount is a host folder owned by that user, not a root-created one (on Linux, together with `--user` this is what lets the non-root container write it) | FR-9.2; FR-9.3 |
| EC-9.4 | State consistency | A stopped container named `trade-digital-assistant` exists | Start removes it and runs a fresh one | FR-9.15; A2 |
| EC-9.5 | Concurrency | Port 8000 already used by another process | `docker run` fails; script surfaces Docker's error and exits non-zero; no `db/` change | FR-9.2; A1 |
| EC-9.6 | Environment | Script run from a directory other than the project root | Script resolves the root from its own location and behaves the same | FR-9.2 |
| EC-9.7 | Input boundary | `MASSIVE_API_KEY` empty in `.env` | Container starts with the simulator; health returns 200 | PRD FR-1; FR-9.12 |
| EC-9.8 | State consistency | Stop run while the app is mid-write | Committed SQLite transactions are durable; no partial trade is visible after restart | NFR-9.2; Constitution Principle IV |
| EC-9.9 | Input boundary | `--build` passed when no image exists | Image is built once, not twice | FR-9.11 |
| EC-9.10 | Dependency failure | `frontend/out` missing (backend pytest, dev run) | App starts; `GET /` is 404; API unaffected; no `StaticFiles` startup error | FR-9.10 |
| EC-9.11 | Input boundary | Request for `/api/does-not-exist` with the mount present | Not found response from the app; routes registered before the mount (e.g. `/api/health`) still win | FR-9.10 |
| EC-9.12 | Environment | Native Linux host, invoking uid is not 1000 | Start passes `--user "$(id -u):$(id -g)"`; the container serves and the DB file is owned by the invoking user; without the flag it would exit at startup with `unable to open database file` (Sprint 1 EC-1.9) | FR-9.2; FR-9.3 |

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
| TC-9.8 | integration | `scripts/tests/test_scripts_docker.py` | Start; `curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/api/health` and same for `/`; fetch `/` body | `200` and `200`; `GET /api/health` body `{"status":"ok"}`; `/` body contains `<html` (the export's `index.html`) | AC-9.9, AC-9.10, FR-9.5, FR-9.10 |
| TC-9.9 | integration | `scripts/tests/test_scripts_docker.py` | Hash every file in `db/`; run `stop_mac.sh`; hash again; `docker ps -a -q -f name=trade-digital-assistant` | Hashes identical; container list empty | AC-9.11, FR-9.7 |
| TC-9.10 | integration | `scripts/tests/test_scripts_docker.py` | Run `stop_mac.sh` twice, then `start_mac.sh` twice | All four exit 0 | AC-9.13, FR-9.6, FR-9.16 |
| TC-9.11 | unit | `scripts/tests/test_script_contents.py` | Read the four script files | No occurrence of `docker rm -v`, `volume rm`, `system prune`, `-v trade` named-volume form; mac and Windows scripts both contain `8000:8000`, `/app/db`, `--env-file`, `trade-digital-assistant` and a build flag | AC-9.12, FR-9.14, FR-9.12, NFR-9.2, FR-9.3 |
| TC-9.12 | integration | `scripts/tests/test_scripts_docker.py` | Run `start_mac.sh` with `.env` absent (temp project copy) | Non-zero exit; stderr names `.env`; no container | EC-9.1 |
| TC-9.13 | integration | `scripts/tests/test_scripts_docker.py` | Delete `db/`; run `start_mac.sh` from `/` as cwd with `docker` wrapped by the TC-9.25 shim extended with one extra behaviour (it needs this to record the state), which on a `docker run` call records whether the project `db/` directory exists at that moment | Exit 0; the shim recorded `db/` as existing when `docker run` was invoked (so the script created it, not Docker); the script worked from `/` as cwd; app serves health. The `db/` directory is owned by the invoking uid (D8). Ownership of files inside `db/` is not asserted off Linux (A5) | EC-9.3, EC-9.6, FR-9.2, FR-9.3 |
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
| TC-9.28 | unit | `scripts/tests/test_static_mount.py` | `_STATIC` is computed at import time, so: create `frontend/out/index.html` under a temporary copy of the repo layout (or `monkeypatch` `pathlib.Path.is_dir` / `Path.resolve` for the `_STATIC` value) and then `importlib.reload(app.main)` (restoring and reloading again in teardown); `TestClient`: `GET /`, `GET /api/health`, `GET /api/stream/prices` headers, and compare `app.routes` order | `GET /` is 200 with the index body; `/api/health` is 200 `{"status":"ok"}`; the SSE route still answers `text/event-stream`; the `/` mount is the last entry in `app.routes` | AC-9.9, FR-9.10 |
| TC-9.29 | unit | `scripts/tests/test_static_mount.py` | Ensure the export directory is absent (temporary repo layout without `frontend/out`, or `monkeypatch` so `_STATIC.is_dir()` is false), `importlib.reload(app.main)`, then use `TestClient` | App imports and starts; `GET /` is 404; `GET /api/health` is 200 | AC-9.14, EC-9.10, FR-9.10 |
| TC-9.30 | unit | `scripts/tests/test_static_mount.py` | With the export directory absent (reload as in TC-9.29), record the route set and assert it has no `starlette.routing.Mount` and no route with path `/`; reload with the directory present (TC-9.28 setup), compare route sets, then `GET /api/does-not-exist` | Absent: no `Mount`, no `/` route, route set equals the pre-mount set; present: the only added entry is the `/` mount; the unknown API path does not return `index.html` content | AC-9.14, EC-9.11, FR-9.10 |
| TC-9.31 | unit | `scripts/tests/test_static_mount.py` | `git diff` of `backend/app/main.py` against its content before Sprint 9's commit (the baseline is `app/main.py` at the parent of that commit, not a separate "Sprint 8 version") | Only the `StaticFiles`/`Path` import and the conditional mount block were added, located after all `include_router` calls; no other line changed | AC-9.15, FR-9.10 |
| TC-9.32 | unit | `scripts/tests/test_dockerfile.py` | Read root `.dockerignore` | Lines `**/node_modules`, `**/.next`, `**/.venv`, `**/__pycache__`, `db/` all present; no line excludes `backend/db` (no `**/db`, `db` at depth, or `backend/db`) | AC-9.16, FR-9.17 |
| TC-9.33 | integration | `scripts/tests/test_scripts_docker.py` | With host marker files `frontend/node_modules/.tda-marker` and `backend/.venv/.tda-marker` (create if absent) and a host `db/trade-digital-assistant.db` placeholder, build with `docker build --target frontend -t tda-frontend-probe .` and run `docker run --rm tda-frontend-probe sh -c 'test ! -e /build/frontend/node_modules/.tda-marker'` (the marker check runs in the Node stage, where `/build` exists); then build the final image and run `docker run --rm trade-digital-assistant sh -c 'test ! -e /app/backend/.venv/.tda-marker && test -d /app/backend/db && test ! -e /app/db/trade-digital-assistant.db'` | Both commands exit 0: markers absent from the Node stage and the final image, `backend/db` package present, host database file not copied | AC-9.16, FR-9.17 |
| TC-9.34 | unit | `scripts/tests/test_dockerfile.py` | Parse the final stage of `Dockerfile` (after the last `FROM`) | `ARG APP_UID=1000`, `ARG APP_GID=1000`, `USER app:app` after `uv sync --frozen` and before `CMD`, `PYTHONDONTWRITEBYTECODE=1`; `CMD` is JSON argv starting with `uvicorn` and contains no `uv`/`run`; no `uv run --no-sync` anywhere | AC-9.17, FR-9.1, FR-9.9 |
| TC-9.35 | integration | `scripts/tests/test_scripts_docker.py` (needs Docker) | On the final image: `docker image inspect -f '{{.Config.User}}'`; run it and read `/proc/1/status` `Uid:`; `docker run --rm --entrypoint sh <image> -c` with `touch /app/backend/p`, `touch /app/frontend/out/p` (both must fail) and `touch /app/db/p && rm /app/db/p` (must pass) | User `app:app`; uid `1000`, not `0`; the two code-dir writes fail, the `/app/db` write succeeds. Sprint 1 TC-1.24 and TC-1.25 cover the same checks against the Sprint 1 skeleton | AC-9.17, FR-9.1, FR-9.9 |
| TC-9.36 | unit | `scripts/tests/test_script_contents.py` | Read the four scripts | `start_mac.sh`: `mkdir -p` of `db` appears before the `docker run` line, `uname` check and `--user` with `id -u` and `id -g` appear, and `--user` is only on the Linux branch. `start_windows.ps1`: a `New-Item`/`mkdir` of `db` appears before `docker run`, and `--user` is absent. Neither contains `--user root` or `-u 0` | AC-9.18, FR-9.2, FR-9.3, FR-9.14 |
| TC-9.37 | integration | `scripts/tests/test_scripts_docker.py` | Run `start_mac.sh` with `docker` wrapped by the TC-9.25 recording shim and a `uname` shim first on `PATH`: once printing `Linux`, once `Darwin` (shim `docker` records the `run` argv and whether `db/` existed; it need not start a container) | Linux: argv contains `--user <id -u>:<id -g>` and `db/` existed; Darwin: argv has no `--user`, `db/` existed | AC-9.18, EC-9.12, FR-9.2, FR-9.3 |

## 7. Constitution and non-functional checks

| Principle / NFR | How this sprint meets it | Verified by |
|---|---|---|
| I. Fixed v1 Scope | Only PRD EP-5 items plus the user-approved static mount and `.dockerignore` (D6, D7); no compose, no hosted deploy, no browser auto-open (idea.md "optionally") | review check; A4 |
| II. One Shared Validation Path | Not touched; packaging adds no trade or watchlist route | review check |
| III. Simulated Money | The disclaimer ships in the frontend built into the image (Sprint 6); packaging adds no copy | TC-9.8 (index served) |
| IV. Data Integrity | Bind mount; scripts never delete `db/`; no `docker rm -v` | TC-9.7, TC-9.9, TC-9.11, TC-9.18 |
| V. Single-User Simplicity | No auth added to health or app; one container | TC-9.8 |
| II/IV guard on `app/main.py` | Only the conditional mount is added; no route, no state change | TC-9.31, TC-9.30 |
| VI. Test-Gated Delivery | Packaging checks run against the real image | TC-9.1 to TC-9.33 |
| NFR-9.1 | One image, port 8000, no compose | TC-9.2, TC-9.23 |
| NFR-9.2 | Durable across stop/start | TC-9.7, TC-9.18 |
| I. Fixed v1 Scope — non-root hardening (traces to FR-9.1, FR-9.2, FR-9.3) | Not in the PRD; added by explicit user decision 2026-10-14 (D8), which resolves the Principle I scope question. No auth or multi-tenancy is added | TC-9.34 to TC-9.37 |

## 8. Out of scope

- Any edit to `app/main.py` other than the one conditional static mount (D6); health route, lifespan and routers stay with Sprints 1/2/3/4/7
- `docker-compose.yml` convenience wrapper (idea.md lists it as optional; not in Touches)
- `test/docker-compose.test.yml` and Playwright E2E against the container (Sprint 10)
- Full restart-durability proof as an E2E story (Sprint 10, US-33)
- Optional cloud deployment (idea.md §11; PRD §9 v2)
- Automatic browser opening by the start script (A4)
- Any new API route; `GET /api/health` is Sprint 1's

## 9. Open items

- **A1** ASSUMPTION Scripts exit non-zero with a one-line message when Docker is unavailable, `.env` is missing, or the port is in use — because idea.md §11 mandates `--env-file .env` and `docker run` fails otherwise and the PRD names no behaviour; if wrong, `.env` becomes optional and the script omits `--env-file`.
- **A2** ASSUMPTION Image and container are both named `trade-digital-assistant`, host port 8000, running as `-d`, and an already-running container is left alone — because idea.md §11 uses the image name `trade-digital-assistant` and the PRD names no container name; if wrong, rename the constant in the four scripts and tests.
- **A3** ASSUMPTION The macOS/Linux flag is `--build` (idea.md) and the Windows equivalent is `-Build` — because PowerShell convention uses single-dash parameters; if wrong, accept `--build` there.
- **A4** ASSUMPTION The scripts do not open the browser — because idea.md says "Optionally opens the browser", the PRD and plan do not require it, and Constitution I forbids adding behaviour without a source; if wrong, add an `open`/`xdg-open`/`Start-Process` line.
- **A5** ASSUMPTION (revised 2026-10-14, D8) File ownership of `db/` on native Linux is handled by `--user "$(id -u):$(id -g)"` from `start_mac.sh`, so the SQLite file is owned by the invoking user; Docker Desktop (macOS/Windows) maps ownership and gets no flag. Native-Linux behaviour is verified only by the recording-shim test (TC-9.37) and by Sprint 1's volume-based ownership approximation (TC-1.29), not on a real Linux host; if wrong, add a Linux CI run.
- **A6** ASSUMPTION Windows behaviour is verified statically only (substring and parse checks in TC-9.11, TC-9.22, TC-9.24), not by running PowerShell against Docker, because the test environment is macOS/Linux; if wrong, add a Windows CI run.
- **D1** DECISION The Node stage uses `npm ci` if a `package-lock.json` exists, else `npm install` — verify against `frontend/` and follow the code; rationale: reproducible builds.
- **D2** DECISION The static export is copied to `/app/frontend/out`, so `Path(__file__).resolve().parents[2] / "frontend" / "out"` finds it both in the container and in a dev checkout (replaces the earlier `/app/static` placeholder) — rationale: one path expression, no env var.
- **D3** DECISION Tests for this sprint live in `scripts/tests/` (inside `scripts/**`) as Python files run with pytest; Docker-dependent tests are marked slow/requires Docker, following Sprint 1 TC-1.18.
- **D4** DECISION Scripts resolve the project root from their own path, and use `docker image inspect` to decide whether an image exists — rationale: works from any cwd and needs no state file.
- **D5** DECISION (revised 2026-10-14) The container `CMD` runs `uvicorn` directly from the venv on `PATH` (no `uv run`, no `--no-sync`) — rationale: dependencies are installed at build time by `uv sync --frozen`, so the container needs no network access, `HOME` or writable cache to start (TC-9.27), and the non-root user needs no write access outside `/app/db`.

- **D6** DECISION (user, 2026-10-10, answers C1) Sprint 9 owns the static mount: exactly one edit to `app/main.py`, a `StaticFiles(directory=<frontend/out path>, html=True)` mount registered LAST at `/` and only when the directory exists, so backend pytest and dev runs without a built frontend start; with the directory absent `app.routes` has no `Mount` and no `/` route and the route set equals the pre-mount set, and with it present only the `/` mount is added (TC-9.29, TC-9.30). Sprint 1 TC-1.3 ("exactly /api/health") cannot literally pass at Sprint 9 because Sprints 2, 3, 4 and 7 add routes and none amended it, and it depends on the filesystem; that test is stale for later sprints and sits outside Sprint 9 Touches. Tests that enumerate routes (e.g. Sprint 7 TC-7.45) must run with `frontend/out` absent or account for the `/` mount. No other edit to `app/main.py`.
- **D7** DECISION (user, 2026-10-10, answers Q1) A root `.dockerignore` (`**/node_modules`, `**/.next`, `**/.venv`, `**/__pycache__`, root-only `db/`) is in Sprint 9 Touches; `backend/db/` (Python package) is not excluded.
- **D8** DECISION (user, 2026-10-14) Non-root container as a user-approved v1 hardening (resolves the Principle I scope question; no PRD FR number, no new requirement number introduced; traces to FR-9.1, FR-9.2, FR-9.3 and Sprint 1 FR-1.10, FR-1.11). Image user `app` (`APP_UID`/`APP_GID`, default 1000). `start_mac.sh` creates `db/` as the invoking user and passes `--user "$(id -u):$(id -g)"` only on Linux; Docker Desktop and Windows PowerShell pass none. The Windows variant is verified statically only (A6).

## 10. Coverage

`python3 .claude/agents/technical-product-manager/skills/tracing-spec-coverage/scripts/check_spec.py planning/specs/sprint-9.md --plan planning/sprint.md --sprint 9` -> `OK`. Status is `ready`: section 9 holds no open Q or C.
