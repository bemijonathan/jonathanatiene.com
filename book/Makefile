.PHONY: check preview html pdf epub lab marimo sync sync-training

check:
	uv run python scripts/check_book.py

preview:
	quarto preview

html:
	quarto render

pdf:
	quarto render --profile pdf

epub:
	quarto render --profile epub

lab:
	uv run jupyter lab

marimo:
	uv run marimo edit

sync:
	uv sync

sync-training:
	uv sync --extra training

