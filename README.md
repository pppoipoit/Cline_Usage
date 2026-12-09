English | [ไทย](README.th.md)

# ⚡ Cline Usage

Local dashboard for Cline (VS Code) usage & cost — totals by model, day & hour, charts, monthly budget, CSV export. Pure Python stdlib, single-file Windows .exe

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![OS](https://img.shields.io/badge/OS-Windows%2010%2F11-0078D6?logo=windows11&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-60%20passed%2C%201%20skipped-2EA043?logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow?logo=opensourceinitiative&logoColor=white)
[![Latest Release](https://img.shields.io/github/v/release/pppoipoit/Cline_Usage?label=Latest%20Release&color=2EA043&logo=github)](https://github.com/pppoipoit/Cline_Usage/releases/latest)

## ✨ Features

- **Totals by model, day & hour** — grouped by (model, provider); summary cards, charts, daily summary, monthly budget, most expensive requests
- **CSV export** from the dashboard and CLI
- **Incremental sync** — only new rows are fetched from the Cline API; cached locally
- **Desktop `.exe`** — double-click `ClineUsage.exe`, the browser opens `http://127.0.0.1:8765` automatically, and the program exits itself ~10 s after you close the tab (or click the ⏻ button)
- **Console `.exe`** — `ClineUsage-cli.exe cli --today` for text summaries
- **API key kept server-side only** — the web page never sees the key

## 🚀 Quick Start (.exe — recommended)

1. Download `ClineUsage.exe` from [the latest release](https://github.com/pppoipoit/Cline_Usage/releases/latest).
2. Place your API key in a file named **`cline_api_key.txt` next to `ClineUsage.exe`**. Create a key at <https://app.cline.bot/dashboard/account> → API Keys — it must be the full key starting with `sk-`.
3. Double-click **`ClineUsage.exe`** → your browser opens the Dashboard automatically.
4. Close the tab when done → the program exits itself in ~10 seconds (or click ⏻ top-right).

Text summary: `ClineUsage-cli.exe cli --today` — full user guide (Thai): [docs/user-guide.md](docs/user-guide.md)

## 🐍 Run from Source

```powershell
python -m pip install -e ".[dev]"   # dev tools only; the runtime needs zero dependencies · Python ≥ 3.8
python -m cline_usage               # Dashboard
python -m cline_usage cli --days 7  # text mode
python -m pytest                    # test suite
```

Build the `.exe` (Windows only): `scripts\build.cmd`

## ⚙️ Configuration (environment variables)

| Variable | Meaning | Default |
|---|---|---|
| `CLINE_API_KEY` | API key (takes precedence over `cline_api_key.txt`) | — |
| `CLINE_USAGE_HOME` | Cache/log folder (also where the key file is looked up) | `.exe`: `%LOCALAPPDATA%\ClineUsage` · source: `./data` |
| `CLINE_COST_DIVISOR` | Divisor converting raw `costUsd` to USD | `100000000` |
| `CLINE_CA_BUNDLE` | Root CA bundle `.pem` for HTTPS (fixes old root stores on Windows 7) | system store |
| `CLINE_TZ_HOURS` | Timezone for CLI text mode (e.g. `7`) | system local |
| `CLINE_API_BASE` | API base URL (for testing/mock) | `https://api.cline.bot/api/v1` |

## 📁 Project Structure

```text
cline-usage/
├─ src/cline_usage/        Program code (stdlib only)
│  ├─ config.py            Env constants & file locations
│  ├─ records.py           Row conversion/cleaning (money units, cache, time)
│  ├─ api.py               Cline API client + incremental sync
│  ├─ store.py             CSV cache / summary JSON
│  ├─ stats.py             Aggregation
│  ├─ cli.py               Text mode
│  ├─ server.py            Dashboard (local HTTP server)
│  └─ web/                 Single-page index.html + logo/favicon
├─ tests/                  pytest (61 tests)
├─ docs/                   Documentation (see docs/README.md) · prompts/ = Cline prompts
├─ packaging/              PyInstaller spec + entry point
├─ scripts/                build_exe.py, build.cmd, make_icon.py
├─ assets/                 Cline.ico (original), app.ico (.exe icon)
├─ .github/workflows/      CI
├─ pyproject.toml · CHANGELOG.md · .gitignore · .editorconfig
```

## 🧪 Testing Status

- `pytest`: **60 passed, 1 skipped** (61 total) on CPython 3.8.20 — the skipped test needs `openssl`, which is not installed on this machine
- `ruff`: clean · `vermin`: code targets Python ≥ 3.7 (compatible with the 3.8 target)
- Validated against **17,481 real rows**: totals match an independent pandas calculation

Honest caveats:

- The `.exe` is **smoke-tested under Wine only — never on real Windows**
- The Cline API is tested with a **mock only — never against the real API**
- The cost divisor (`costUsd ÷ 1e8 = USD`) is **not yet verified against the official Cline dashboard** — see [docs/adr/0001-cost-unit.md](docs/adr/0001-cost-unit.md)
- GitHub Actions CI has **not been run yet**

## 🪟 Windows 7

The code supports Python 3.8, but the released `.exe` is built with Python 3.12 → **Windows 10/11 only**. A Windows 7 build (Python 3.8) is documented in [docs/windows7-build.md](docs/windows7-build.md) but is **not released and untested on real Windows 7**.

## 📄 License

[MIT](LICENSE) — `Copyright (c) 2026 pppoipoit x DRKMTTR Studio`. The Cline logo belongs to Cline.

## 📚 Docs (Thai)

Full documentation in Thai: [docs/README.md](docs/README.md) — includes the user guide, architecture, data model, API reference, security, development/release guide, and Windows 7 build notes.