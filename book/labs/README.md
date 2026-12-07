# Labs

Labs are executable lessons, not decorative notebooks.

## Source convention

- Write new Python lessons as Marimo notebooks (`.py`).
- Preserve the existing Quarto environment check and any lab already written in `.qmd`. Let Quarto generate and retain `.ipynb` output for those when required.
- Keep Jupyter dependencies installed while existing Quarto labs require them.
- Place reusable logic in `examples/python` or `examples/javascript`.
- Keep downloaded weights and generated datasets outside Git.

## Launch

From `book/`:

```bash
uv run marimo edit labs/chapter04/01_dataset_files.py
```

or `make marimo` for the Marimo server.

## Required lab contract

Every lab must declare:

- the decision or behaviour being tested;
- expected runtime and download size;
- minimum hardware;
- all external artifacts and revisions;
- expected output;
- at least one failure to inspect;
- cleanup instructions;
- the lesson the measurement supports.

## Version 0.1 labs

1. Trace one model from repository to result.
2. Compare three candidates with a constraint-first matrix.
3. Run the same supported task in Python and JavaScript.
4. Prepare data and train a small adapter.
5. Evaluate two systems and a baseline.
6. Build the monitored capstone application.

Available now: the Quarto environment check and [Chapter 4's dataset anatomy lesson](chapter04/README.md), including local and browser-only launch instructions. Other lessons remain planned. A chapter's lab is written while the chapter is drafted so the prose cannot outrun the evidence.
