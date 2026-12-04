# Garmin Athlete Analytics Platform

[![Tests](https://github.com/yigitsarpavci/garmin-athlete-analytics-platform/actions/workflows/tests.yml/badge.svg)](https://github.com/yigitsarpavci/garmin-athlete-analytics-platform/actions/workflows/tests.yml)
[![Coverage](https://img.shields.io/badge/coverage-72%25-yellowgreen)](#testing)
[![Security: CodeQL](https://img.shields.io/badge/security-CodeQL%20%7C%20Dependabot-success?logo=github)](https://github.com/yigitsarpavci/garmin-athlete-analytics-platform/security)

A personal training-analytics app built on my own Garmin data. A Node script pulls 93 days of activities, sleep, overnight HRV, body weight, strength sets and 1 Hz `.fit` streams from Garmin Connect through an MCP server; a Python engine turns them into training-load (ACWR) guidance, a weekly plan, post-workout debriefs and an AI coach; and a local dashboard (also packaged as a native macOS app) shows it on one screen.

> **Turkish Documentation:** Detaylı Türkçe dokümantasyon için [README_TR.md](README_TR.md) dosyasına göz atabilirsiniz.

---

## Quick Start

```bash
pip install -r requirements.txt
python3 app/server.py --demo   # synthetic data, no Garmin account needed
# open http://localhost:8085
```

---

## Screenshots

![Tour](docs/screenshots/tour.gif)

| | |
|---|---|
| ![Overview: HRV, VO2 max, ACWR load, weekly quotas](docs/screenshots/overview.jpg) | ![Per-sport breakdown](docs/screenshots/sports.jpg) |
| *Overview: HRV, VO2 max, ACWR load, weekly quotas* | *Per-sport breakdown* |
| ![Workout history](docs/screenshots/history.jpg) | ![Analytics: correlations and 93-day ranges](docs/screenshots/analytics.jpg) |
| *Workout history* | *Analytics: correlations and 93-day ranges* |

---

## What It Does

- **Training load.** Reads Garmin's acute (7-day) and chronic (28-day) load and applies Gabbett's acute:chronic workload ratio bands: 0.80–1.30 is the target range, above 1.30 the plan stops adding runs, and from 1.50 it recommends a deload.
- **Weekly plan.** Two full-body strength sessions (alternating Workout A / B, 5×5) and two to three runs, named after Garmin Quick Workouts (Interval, Tempo, Zone 2) with heart-rate bands from the athlete's own max HR. When Garmin's three load-focus bars are already full, the run target drops and a deload is suggested instead of extra volume. Lift targets come from the athlete's own set history.
- **Post-workout debrief.** Each session is compared on five points: load and ACWR, Garmin training status with current VO2 max, the last 24 h of biometrics (weight, resting HR, HRV, sleep, Body Battery), heart rate against the previous session of the same type, and strength tonnage and PRs.
- **High-resolution data.** A binary `.fit` decoder (`app/engine/fit_stream_parser.py`) extracts 1 Hz heart rate, cadence, stride length, ground contact time and vertical oscillation; the engine also loads 5-minute overnight HRV (used for Garmin's HRV baseline) and daily respiration files.
- **AI coach.** Chat that tries Gemini (Google GenAI SDK), then OpenAI (`gpt-4o-mini`), then a locally installed Antigravity `agy` CLI, and falls back to deterministic rule-based answers when none is available. The prompt carries the current load, plan and recent sessions.
- **Sync.** Incremental Garmin sync every 15 minutes (`GARMIN_SYNC_INTERVAL_SEC`), quick retries when Garmin data is incomplete, a cross-process fetch lock, an adaptive session keep-alive (checks every 4 minutes, contacts Garmin only when the last contact is over 14 minutes old), and automatic reload when data files change.
- **Demo mode.** `--demo` (or `GARMIN_DEMO_MODE=1`) runs everything on synthetic data in `sample_data/` without a Garmin account.

---

## Architecture

```mermaid
flowchart TD
    subgraph Data Layer
        A[Garmin Smartwatch Sensors] -->|Biometrics / FIT| B[Garmin Connect Cloud]
        B -->|OAuth / Session| C[Garmin Connect MCP Server]
        C -->|REST / JSON| D[Local Data Store data/*.json]
    end

    subgraph Analytics & Physiology Engine
        D --> E[GarminAthleteEngine]
        E --> F[Firstbeat ACWR & Load Profiler]
        E --> G[Cardiac Efficiency Calculator]
        E --> H[5x5 Progressive Overload Engine]
        E --> I[Daily Energy & Macro Calculator]
        E --> J[5-Point Post-Workout Debrief]
    end

    subgraph Presentation & Delivery
        E -->|REST API| K[Python HTTP Server :8085]
        K --> L[Live Dark-Mode Telemetry Dashboard]
        E -->|Live Coaching Context| M[AI Athletic Coach]
    end
```

---

## Formulas

| Metric | Formula | Used for |
| :--- | :--- | :--- |
| **ACWR** | acute load ÷ chronic load (Garmin's 7-day and 28-day values) | Target 0.80–1.30; above 1.30 no extra runs; ≥ 1.50 deload |
| **Efficiency factor** | speed (m/min) ÷ average heart rate | Aerobic trend between comparable runs; Zone 2 pace |
| **Daily energy target** | 28-day Garmin `total_kcal` mean × day factor − 500 kcal (floored at Garmin `bmr_kcal`) | Daily calorie intake when weight > `target_weight_kg` + 0.5 kg |
| **Macros** | 2.0 g/kg protein, 0.9 g/kg fat, remainder carbs | Daily macro split for rest, gym and run days |

## 5-Point Post-Workout Debrief Protocol

Following every session, the platform benchmarks live telemetry against baseline records and reports five points:

1. **Training load and ACWR:** session EPOC, acute and chronic load, and their ratio.
2. **Productive status:** the training status with its reason and the current VO2 max.
3. **Daily biometrics:** weight, resting heart rate, HRV, sleep, Body Battery and stress.
4. **Same-sport heart-rate comparison:** average and maximum heart rate against the previous similar session.
5. **Gym tonnage and records:** total volume, its change since the last session, and per-exercise sets.

---

## Testing

```bash
make test   # or python3 tests/run_tests.py
```

103 tests (unit, API, data-integrity, security and UI-contract) cover the load and quota calculations, weekly-plan transitions (Monday reset, carrying over a deficit, off-plan runs), `.fit` and high-resolution stream parsing, the API endpoints, the security headers and host checks, and parity between the engine on real-shaped and synthetic data. Statement coverage of `app/` is 72% (CI, Python 3.12) and CI fails below 70%. CI runs on Python 3.10 and 3.12, lints with ruff, and fails if the precompiled Tailwind CSS is stale.

---

## Design Decisions & Trade-offs

- **Standard-library HTTP server.** `ThreadingHTTPServer` plus a small router keeps the runtime to Python, pandas and NumPy, which matters for a desktop app that starts its own server. The cost is hand-written routing, headers and request limits that a framework would provide.
- **Garmin's load values, not a re-implementation.** Acute/chronic load and training status come from Garmin (Firstbeat) rather than being recomputed, so the dashboard agrees with the watch; the engine adds the decisions on top (ACWR bands, plan, deload).
- **Local-first by design.** Data is stored and served locally: the server binds to `127.0.0.1`, rejects foreign hosts and origins, and vendors its UI libraries so no CDN is contacted. The exception is the AI coach: when an LLM provider is configured or the `agy` CLI is installed, chat prompts (which include training and health context) are sent to that provider.
- **Rules first, LLM second.** Plans, thresholds and debriefs are deterministic and tested; the AI coach only explains them, and works without a key.
- **Mixins over one engine class.** `GarminAthleteEngine` is composed from focused mixins (load, quota, sleep, strength, debrief), which keeps files small but couples them through shared state.

## Known Limitations

- **Single athlete.** One profile and one data folder; there is no multi-user support.
- **Depends on an unofficial Garmin API.** Sync goes through a community MCP server and Garmin Connect's web session; Garmin changes can break it (demo mode keeps working).
- **Guidance, not medical advice.** The thresholds are population-level heuristics from the literature, not individual injury predictions.
- **Turkish product copy.** UI text, coaching messages and engine comments are Turkish (see below); the code identifiers and this README are English.
- **The macOS app is unsigned** (ad-hoc) and Apple Silicon only.

---

## REST API Reference

| Endpoint | Method | Description |
| :--- | :---: | :--- |
| `/api/status` | `GET` | Health check, demo/live flag, and rolling session JWT/lease metadata. |
| `/api/session/keepalive` | `GET` / `POST` | Adaptive Garmin session keep-alive heartbeat and lease renewal. |
| `/api/overview` | `GET` | Aggregated 93-day athlete overview, flexible weekly quota, weight, VO2 max, and sleep scores. |
| `/api/post-workout-debrief` | `GET` | 5-point post-workout telemetry debrief with optional `?idx=` query selector. |
| `/api/daily-protocols` | `GET` | 8 flexible workout and recovery protocol templates with progressive weights and nutrition targets. |
| `/api/gym-history` | `GET` | Paginated (`?limit=&offset=`) gym sessions with exercise-level sets, volume metrics and personal records (PRs). |
| `/api/activities` | `GET` | All recorded Garmin activities (sport filter supported). |
| `/api/correlations` | `GET` | Pearson correlation matrix with p-values. |
| `/api/progression` | `GET` | Weekly run volume (2 vs 3 runs), A/B 5×5 strength progression and deload assessment. |
| `/api/sync` | `POST` | Trigger Garmin Connect sync with rolling lease reload fallback. |
| `/api/chat` | `POST` | Context-aware AI coach chat (Gemini / OpenAI / `agy` CLI / rule-based fallback). |

---

## Local Setup

### Prerequisites
- Python 3.10+ and `pip install -r requirements.txt` (pandas, numpy)
- (Optional) Node.js 18+ for live Garmin Connect telemetry sync (`make fetch`)
- (Optional) Google GenAI or OpenAI API key for live AI coaching (install the SDK too: `pip install google-genai` or `pip install openai`):
  ```bash
  export GEMINI_API_KEY="your-gemini-api-key"
  # or
  export OPENAI_API_KEY="your-openai-api-key"
  ```

### 1. Launch as macOS Desktop App (Recommended on macOS) or Web Dashboard

- **macOS Native App (`WKWebView`, macOS 13+ only):**
  ```bash
  bash macos/build_app.sh
  ```
  Installs the native macOS desktop app (`Garmin 2.0.app`) to `~/Desktop` and `~/Applications`. A prebuilt, ad-hoc-signed Apple Silicon build is attached to the [v1.0.0 release](https://github.com/yigitsarpavci/garmin-athlete-analytics-platform/releases/tag/v1.0.0): on first launch it asks for the repository folder (it runs the local Python server), and macOS may require right-click → Open because the app is not notarized. Clicking the app starts the local server automatically, keeps data synced while open, and terminates the background server cleanly when closed.
- **Web Dashboard (macOS / Linux / Windows):**
  ```bash
  make run                       # Live telemetry (or ./scripts/run_app.sh)
  python3 app/server.py --demo   # Offline synthetic demo mode (or GARMIN_DEMO_MODE=1)
  ```
  `make run` needs a POSIX shell; on Windows start the server with `python app/server.py`.
  Open your browser at `http://localhost:8085`.

### 2. Run All Tests
```bash
make test         # or python3 tests/run_tests.py
```

### 3. Sync Fresh Telemetry from Garmin Connect
```bash
npx -y @etweisberg/garmin-connect-mcp   # once: install the Garmin Connect MCP and sign in
make fetch                              # or node ./scripts/fetch_garmin_data.mjs
```
The fetcher reuses that MCP's client and its saved session (`~/.garmin-connect-mcp/session.json`).

---

## Athlete Profile (nothing personal lives in the code)

Age, height, gender and goals are **never hard-coded**. They are read at runtime, in this order:

1. `data/athlete_profile.json` – optional overrides you write yourself (git-ignored). Copy [`athlete_profile.example.json`](athlete_profile.example.json) and edit it.
2. `data/raw_profile.json` – downloaded from Garmin Connect by `make fetch` (birth date → age, height, gender, lactate-threshold HR).
3. Neutral defaults. `/api/overview` then reports `athlete.profile_missing`, so the UI/CLI can tell the user which fields to fill in.

Everything else is derived from the athlete's **own Garmin data**: weight history, max/resting HR, Zone 2 and interval heart-rate bands (percentages of max HR), Zone 2 pace (efficiency factor at Z2 heart rate), interval pace (90% of the current 5K pace), heart-rate zones, lift starting loads (from body weight) and progression (from Garmin set data). Optional profile keys: `target_weight_kg`, `max_hr`, `lactate_threshold_hr`, `goal_5k_time` (e.g. `"24:30"`), `z2_goal_pace` (`"5:00"`), `z2_goal_date` (`"2027-04-15"`). The activity window and the Zone 2 goal timeline are derived from your own date range, Garmin data or profile; there are no hard-coded dates.

## Security & Privacy

The dashboard serves personal health data, so the server is locked down to the local machine:

- Binds to `127.0.0.1` only. Requests whose `Host` header is not `localhost` / `127.0.0.1` / `::1` are rejected (DNS-rebinding defense).
- **No CORS.** The UI is same-origin; requests carrying a foreign `Origin`, or `Sec-Fetch-Site: cross-site`, get `403`. A random website open in your browser cannot read your data or trigger `/api/sync`.
- `GET` endpoints have no side effects (only `POST /api/sync` and `POST /api/session/keepalive` contact Garmin). POST bodies are capped at 1 MB.
- Strict `Content-Security-Policy` (`script-src 'self'`, no inline scripts or inline event handlers: the UI uses `data-calls` attributes and one delegated listener), `X-Frame-Options: DENY`, `nosniff`.
- The UI is fully **offline-capable**: Lucide and the fonts are vendored with pinned versions and SHA-256 hashes in [`app/static/vendor/VENDOR.md`](app/static/vendor/VENDOR.md). No CDN is contacted at runtime.
- Personal telemetry lives in `data/` (git-ignored). Demo mode (`GARMIN_DEMO_MODE=1`) never touches your Garmin account or `data/`.

## Language & Conventions

- **Code identifiers, API keys and file names are English.** Product copy that the athlete reads (UI text, coaching messages, docstrings and comments in the engine) is **Turkish** by design: the app is a personal coaching tool for a Turkish-speaking athlete. The English README exists for developers; [README_TR.md](README_TR.md) summarizes it in Turkish.
- Engine modules are mixins composed by `GarminAthleteEngine`; computation stays in the backend and the UI only renders.
- Any change must keep `python3 -B tests/run_tests.py` green. CI (`.github/workflows/tests.yml`) runs the suite on Python 3.10 and 3.12 against synthetic `sample_data/`.
- Install dependencies with `pip install -r requirements.txt`.

### Developer Tooling
```bash
make css      # rebuild app/static/css/tailwind.css (Tailwind 3.4.17 CLI via npx; no runtime compiler in the browser)
make lint     # ruff over app/ and tests/ (CI also checks scripts/)
make test     # 103 tests
```
CI also fails when `css/tailwind.css` is stale. The Garmin sync is **incremental** (finalized days are cached; `node scripts/fetch_garmin_data.mjs --full` forces a complete refresh).

## Project Structure

```
garmin-athlete-analytics-platform/
├── app/                              # Web server, analytics engine & UI
│   ├── server.py                     # REST API and static asset server
│   ├── garmin_engine.py              # Sports science & ACWR orchestrator
│   ├── ai_coach.py                   # Multi-provider LLM coaching service
│   ├── engine/                       # Modular telemetry, quota & morphology mixins
│   └── static/                       # Dark-mode modular web dashboard (vendor/: pinned offline libs & fonts)
├── macos/                            # Native macOS WKWebView app (GarminApp.swift, build_app.sh)
├── tools/                            # Build helpers (build_css.sh)
├── sample_data/                      # Synthetic demo telemetry for quickstarts
├── data/                             # Local Garmin telemetry JSONs (gitignored)
│   └── archive/                      # Archived single-activity raw JSONs
├── scripts/                          # Live sync & launch scripts
│   ├── run_app.sh                    # Web application launcher
│   └── fetch_garmin_data.mjs         # Garmin Connect MCP ingestion script
├── tests/                            # Automated unit & API test suite
│   ├── run_tests.py
│   └── test_*.py                     # 8 files, 103 tests
├── .github/workflows/tests.yml       # CI: tests (3.10/3.12), coverage, ruff, Tailwind CSS and JS checks
├── requirements.txt                  # pandas, numpy (+ optional AI / FIT extras)
├── Makefile                          # Unified run, test, fetch, css, lint and clean shortcuts
├── README.md                         # English documentation
├── README_TR.md                      # Turkish documentation
└── LICENSE                           # MIT License
```

---

## Stack

Python 3.10+ (standard-library HTTP server, pandas, NumPy) · Node.js MCP client for Garmin Connect · vanilla JavaScript with hand-built SVG/CSS charts, precompiled Tailwind · Swift / WKWebView macOS wrapper · unittest, ruff, GitHub Actions, CodeQL, Dependabot.

## License

[MIT](LICENSE) · Yiğit Sarp Avcı · [GitHub](https://github.com/yigitsarpavci) · [LinkedIn](https://www.linkedin.com/in/yigitsarpavci)
