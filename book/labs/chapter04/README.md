# Chapter 4 code companion

`01_dataset_files.py` teaches the anatomy of a dataset through eight fictional
support tickets. It includes record inspection, input/target/metadata roles,
CSV/JSONL/Parquet round-trips, schema validation and opt-in downloads/local saves.
The fixture is embedded in the notebook so browser exports need no data server.
No models, external datasets, credentials or GPU are required.

Run commands from `book/` after `uv sync`:

```bash
# Edit the Python cells interactively.
uv run marimo edit labs/chapter04/01_dataset_files.py

# Reader view with Python running locally; visit http://localhost:2718.
uv run marimo run labs/chapter04/01_dataset_files.py --include-code --headless --port 2718

# Export an interactive lesson that executes Python inside the browser.
uv run marimo export html-wasm labs/chapter04/01_dataset_files.py --mode edit -o artifacts/chapter04/web
uv run python -m http.server 2719 --bind 127.0.0.1 --directory artifacts/chapter04/web
```

Open <http://localhost:2719> for the WebAssembly version. Keep the server command
running during review; stop it with Ctrl-C. Serve the export over HTTP rather than
opening `index.html` directly. The web version fetches the Python runtime and
packages from their CDNs on first use, so it requires internet access. The export
does not need a Python backend when hosted publicly. This command only previews
it locally; it does not publish anything.

The browser uses packages available in Pyodide, which can differ from the local
`uv.lock` versions. The notebook declares its minimal web dependencies separately
in PEP 723 metadata; the shared book environment remains the local default.
CSV and JSONL use the Python standard library; Parquet uses PyArrow. Verify the
export in an actual browser whenever changing these dependencies.

Local saving creates a new folder under `artifacts/chapter04/dataset-files/` each
time. In the browser-only version, use the download control instead. To clean up,
remove the generated export folders you no longer need. No other lessons are
implemented by this example.
