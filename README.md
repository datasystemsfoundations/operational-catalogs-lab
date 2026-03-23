# Lakehouse REST Catalogs: Architecture & Ecosystem

Hands-on lab exploring the Iceberg REST Catalog (IRC) — the thin HTTP gateway that turns a pile of Parquet files on S3 into a managed lakehouse. Covers the slim wire protocol, governance vs operational catalogs, the vendor landscape (Polaris, Unity, Glue, Nessie, Gravitino), and why the file-sharing model forces open standards adoption.

## Files

| File | Purpose |
|------|---------|
| `setup.sh` | Installs all dependencies (one-time) |
| `lab_rest_catalog.ipynb` | The lab notebook — run this |
| `catalog_viz.py` | Graphviz visualizer for catalog architectures and wire protocols |
| `.gitignore` | Keeps generated files out of the repo |

All generated artifacts (images) are written to `_output/` at runtime.

## Setup

```bash
# 1. Install dependencies
bash setup.sh

# 2. Activate the virtual environment
source .venv/bin/activate

# 3. Open the lab
jupyter notebook lab_rest_catalog.ipynb
```

## Prerequisites

- Python 3.10+
- macOS or Linux
