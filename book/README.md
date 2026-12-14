# Hugging Face for Humans

Local-first source for *Hugging Face for Humans: A Software Engineer's Guide to Choosing, Evaluating, Fine-Tuning and Shipping Open Models*.

This repository is an independent educational project. It is not affiliated with or endorsed by Hugging Face, Inc.

## Version 0.1 outcome

The book begins as a clean, structured outline:

- eight parts;
- eight outline files containing 80 section headings ready for drafting;
- one end-to-end capstone;
- a searchable HTML book and downloadable PDF;
- all examples tested against the locked local environment.

The first release is complete when it fulfils the reader promise. It does not need to document the entire Hugging Face ecosystem.

## Repository map

```text
book/
├── _quarto.yml                 # HTML book configuration
├── _quarto-pdf.yml             # PDF profile
├── _quarto-epub.yml            # EPUB profile
├── index.qmd                   # Book landing page
├── preface.qmd                 # Author's reason for writing
├── chapters/                   # Eight part outlines with 80 sections
├── appendices/                 # Setup and glossary
├── labs/                       # Executable reader exercises
├── examples/                   # Reusable Python and JavaScript code
├── diagrams/                   # Text-based and hand-drawn figure sources
├── editorial/                  # Scope, voice and delivery controls
├── research/                   # Source and fact-checking records
├── scripts/                    # Local manuscript checks
├── references.bib              # Citations
└── pyproject.toml              # Python environment
```

## Local setup

### 1. Install system tools

Install these once:

- [Quarto](https://quarto.org/docs/get-started/)
- Python 3.11 or 3.12
- [uv](https://docs.astral.sh/uv/)
- Node.js 20 or later
- Git
- Chrome or Chromium for diagram rendering

PDF output also requires a TeX installation. Quarto can install TinyTeX after Quarto itself is available.

### 2. Create the Python environment

```bash
cd book
uv sync
source .venv/bin/activate
```

Include the optional training stack only when working on Part 4:

```bash
uv sync --extra training
```

### 3. Preview the book

```bash
quarto preview
```

The default build is HTML because it is fast and does not require TeX.

### 4. Run the notebooks locally

New Python labs are Marimo notebooks:

```bash
uv run marimo edit labs/chapter04/01_dataset_files.py
```

Existing Quarto labs still run through Jupyter when required:

```bash
uv run jupyter lab
```

Quarto can execute `.qmd` labs and retain generated `.ipynb` files. The generated notebooks are build artifacts; the readable sources remain the source of truth.

### 5. Build release formats

```bash
quarto render
quarto render --profile pdf
quarto render --profile epub
```

### 6. Check the manuscript

```bash
uv run python scripts/check_book.py
```

## Authoring rules

- Write prose in `.qmd`, not directly in notebook JSON.
- Use Python for the canonical model, dataset, training and evaluation path.
- Use JavaScript only where browser, Node.js, React, Electron or WebGPU changes the lesson.
- Do not duplicate every example in both languages.
- Every chapter must contain a complete example, expected result, failure case and decision tool.
- Important technical claims need a primary source and an access date.
- Record new ideas in `editorial/BACKLOG.md`; do not expand version 0.1 during the sprint.

## Daily workflow

1. Read the chapter's reader outcome.
2. Write the argument before polishing the prose.
3. Build and run the example.
4. Add evidence and diagrams.
5. Run the manuscript checker.
6. Commit one coherent unit of progress.

## Language decision

The book uses this rule:

> Python for understanding and adapting models; JavaScript for putting models inside products.

Python is the canonical language. JavaScript appears where browser and product constraints make it useful.
