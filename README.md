# CSV Data Analyzer

A simple **Streamlit** data analysis app: upload CSV/TSV/Excel (or use the built-in sample), filter rows, view stats, and plot with Plotly.

Works two ways:

| Target | How |
|--------|-----|
| **Streamlit Community Cloud (free)** | GitHub + `requirements.txt` — **no Docker** |
| **Docker** (local / VPS / Render / Fly / Railway) | `Dockerfile` in this repo |

> Streamlit Community Cloud builds from your GitHub repo and installs `requirements.txt`. It **ignores** `Dockerfile`. Keep Docker for local or other hosts.

---

## Features

- Sample employee dataset or file upload (CSV, TSV, Excel)
- Sidebar filters (categorical + numeric ranges)
- Overview: shape, dtypes, nulls, preview
- Descriptive statistics
- Charts: histogram, box, scatter, bar counts, stacked bar, correlation heatmap
- Download filtered CSV

---

## Quick start (local, no Docker)

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501

---

## Docker

```bash
docker build -t csv-analyzer .
docker run --rm -p 8501:8501 csv-analyzer
```

Open http://localhost:8501

Optional compose-style one-liner:

```bash
docker run --rm -p 8501:8501 -v "%cd%":/app csv-analyzer
```

---

## Deploy to Streamlit Community Cloud (free)

1. Push this folder to a **public** GitHub repository  
   (free tier is easiest with public repos).
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. **New app** → pick the repo, branch, and main file: `app.py`.
4. Click **Deploy**. Cloud installs `requirements.txt` automatically.

### Checklist for Cloud

- [x] `app.py` at repo root (or set path in the Cloud UI)
- [x] `requirements.txt` with pinned-ish versions
- [x] No secrets required for this demo
- [ ] Repo connected to your Streamlit account

If the build fails, open **Manage app → Logs** and fix missing packages in `requirements.txt`.

### Optional: secrets

This app needs none. For future API keys, use Cloud **Secrets** (TOML), not `.env` in git:

```toml
# .streamlit/secrets.toml  (local only — gitignored pattern)
# SOME_API_KEY = "..."
```

---

## Project layout

```
.
├── app.py                 # Streamlit UI
├── requirements.txt       # Cloud + local pip deps
├── Dockerfile             # Container image (not used by Streamlit Cloud)
├── .dockerignore
├── .streamlit/config.toml # Theme + server defaults
├── .gitignore
└── README.md
```

---

## Notes

- Free Cloud apps sleep when idle and wake on visit; first load can be slow.
- Large Excel files may hit memory limits on the free tier — prefer CSV when possible.
- Python **3.11+** recommended (Dockerfile uses 3.11).
