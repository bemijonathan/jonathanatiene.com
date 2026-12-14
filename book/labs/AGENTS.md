# Code companion: instructions for OpenCode and other coding agents

## Purpose and scope

Build runnable teaching examples for *Hugging Face for Humans*. Use **Marimo**
for new Python lessons, organised by book chapter. Keep the explanatory book
prose in Quarto and link it to the corresponding notebooks.

This is the implementation brief, not evidence that the notebooks already exist.
Follow the repository's collaboration and approval instructions. This file does
not independently authorise publishing, uploads or changes outside an agreed task.

The author's Marimo choice supersedes the `.qmd` source convention in the existing
labs README for **new Python lessons**. Preserve the existing Quarto environment
check. Do not remove Jupyter dependencies while existing Quarto labs require them.

Read the relevant chapter, `../editorial/BOOK_BRIEF.md`, and
`../editorial/VOICE_GUIDE.md` before writing a lesson. Check current official Marimo,
Transformers, Datasets and PEFT documentation for the APIs actually used.

## Reader experience

The reader is a software engineer who knows Python but may be learning ML.
Teach one concrete question per notebook. Use this sequence:

1. **Question:** what will we understand or decide?
2. **Explanation:** define the terms needed for this experiment.
3. **Code:** run a small, readable experiment.
4. **Observation:** inspect actual records, tensors, files or measurements.
5. **Experiment:** change one input or setting and compare the result.
6. **Failure:** expose one realistic mistake and show how to recognise it.
7. **Conclusion:** explain what the evidence supports and its limits.

Put explanations beside the cells they explain. Keep the important operations
visible; do not hide tokenisation, splitting, training or saving inside a framework
created for this book. Extract only genuinely shared logic into `examples/python/`
and verify that imports work with the documented launch command.

Each notebook must state prerequisites, minimum hardware, expected runtime,
download size, external artifact IDs and revisions, generated file locations,
expected output, and cleanup instructions. Label unmeasured runtime estimates.
Never invent benchmark results or present illustrative output as an executed result.

## Organisation

Use this initial layout, with paths relative to `book/`:

```text
appendices/code-companion.qmd
labs/
  AGENTS.md
  README.md
  chapter04/
    01_dataset_files.py
    02_dataset_splits.py
    03_training_inputs.py
    04_adapters.py
    05_save_and_reload.py
    fixtures/
      support_tickets.jsonl
```

Future chapters use `chapter01/`, `chapter02/`, and so on, with numbered notebooks.
Create those folders when they contain real lessons, rather than empty scaffolding.

The Code Companion is a reader-facing appendix, grouped by chapter. For each
available notebook, list its question, source link, launch command, requirements
and expected result. Add it to `_quarto.yml` under Appendices. Preserve the eight
main chapters and existing section numbering. Link Chapter 4's relevant sections
to the companion entries. Do not describe planned notebooks as available.

## Environment and Marimo behaviour

- Add Marimo and any directly used dependencies to the existing `pyproject.toml`;
  update `uv.lock`. Use the existing supported Python range and shared `uv`
  environment. Do not introduce a second package manager or virtual environment.
- Store notebooks as valid Marimo `.py` files. Use the installed version's supported
  notebook format and validate it with Marimo's checker.
- Document launch commands from `book/`, for example
  `uv run marimo edit labs/chapter04/01_dataset_files.py`.
- Provide a convenient Makefile target for Marimo and update the labs README,
  book README and local setup appendix to agree with the new workflow.
- Make reactivity intentional: avoid duplicate global definitions, hidden mutable
  state, and dependence on the order in which a reader manually ran cells.
- Gate downloads, training and persistent writes behind explicit run controls.
  Changing a widget must not accidentally start another training job. Batch
  related settings in a submitted form where appropriate.
- Keep a small, deterministic, CPU-only path runnable without credentials or
  downloads. Clearly label any randomly initialised model as a mechanism demo.
  It cannot establish the usefulness of fine-tuning a pretrained model.
- A pretrained extension must be opt-in, pin a verified model revision, state
  resource requirements, and reuse a cache. Do not use invented revision hashes.
- Rendering the book must not launch training, download weights or need secrets.
- Keep small fictional source fixtures in Git. Put generated datasets, weights,
  exports and checkpoints under ignored `book/artifacts/chapter04/` subfolders.
  Ignore Marimo-generated caches as appropriate; preserve notebook source files.

## Chapter 4: one connected example

Use fictional support tickets throughout, consistent with Chapter 3. Include
`ticket_id`, `conversation_id`, `message`, and `queue`. Use these queue labels:
`account_access`, `billing`, `technical`, and `feature`.

Document the fixture's origin and limitations. Include ambiguous tickets and
related messages from the same conversation. Do not use private customer data.
Keep label mappings stable across notebooks. Each lesson must run from a clean
checkout without requiring a previous notebook's generated files.

### 01 — Understand dataset files

- Show a dataset repository tree and distinguish a dataset card (`README.md`),
  split files, records, columns, features and labels.
- Write the same small dataset to CSV, JSONL and Parquet in the generated output
  directory, load each, and compare values and schema explicitly.
- Explain which metadata or types each representation preserves; do not assume
  that identical-looking values imply identical inferred types.
- Connect repository → file → record → field → training input with a small diagram.
- Inspect missing fields or a wrong type and produce an understandable validation
  message. Explain how files would be arranged for a Hub upload; do not upload.

### 02 — Prepare trustworthy splits

- Produce deterministic training, validation and test splits with distinct roles.
- Demonstrate a deliberately flawed split with related conversations crossing
  boundaries, then repair it using conversation groups.
- Check group overlap and exact duplicate messages, including duplicates under
  different IDs. Explain that these checks do not prove absence of semantic leakage.
- Display split sizes and label distributions. Explain small-fixture coverage
  limitations rather than claiming that random splitting guarantees balance.
- Fit any learned preprocessing on training data only. Keep test data out of
  training and checkpoint or hyperparameter selection.

### 03 — Inspect training inputs

- Follow one ticket through text, token IDs, readable tokens, attention mask and
  its classification label. Display tensor shapes for a small padded batch.
- Let the reader change the maximum length and see truncation and padding.
- Explain what contributes to the classification loss. Classification labels
  belong to examples; do not invent per-token class labels or a response loss mask.
- Include a separate, clearly labelled miniature language-model example to explain
  token targets and ignored loss positions. Distinguish attention masks from loss
  masking. If demonstrating instruction tuning, use the chosen model's actual
  chat template and inspect which response tokens are supervised.
- An offline toy tokenizer must be labelled as such, with its limitations stated.

### 04 — Understand adapters

- Use a tiny architecture supported by PEFT, expose its configuration, and show
  the difference between a frozen base and trainable LoRA parameters.
- Print trainable names and counts, including any trainable classification head.
  Show the chosen target modules and why they are appropriate for that architecture.
- Run a bounded training example and inspect actual parameter changes: frozen
  base parameters stay fixed, while intended trainable parameters can change.
- Compare predictions before and after training on the same evaluation inputs.
  Retain a baseline from before mutation; do not compare against a newly randomised
  base. Keep evaluation mode and preprocessing consistent.
- Demonstrate enabling and disabling the adapter. Explain any separately trained
  head or `modules_to_save`; disabling an adapter is not automatically equivalent
  to restoring the complete original classifier.
- Explain that LoRA is one adaptation method. Use a small diagram to locate its
  update in the model; do not imply all adapters use LoRA's mechanism.

### 05 — Save, inspect and reload

- Generate real artifacts and show the actual resulting directory tree. Explain
  the purpose of every file the example writes, including configuration, weights,
  tokenizer files and adapter metadata when present.
- Distinguish a full-model export, an adapter export, and a checkpoint intended
  to resume training. Explain which depends on the base model and which includes
  optimiser, scheduler and random-state information when the trainer saves them.
- Inspect `adapter_config.json` and `adapter_model.safetensors` when produced.
  Explain why adapter weights alone cannot reconstruct the base model.
- Record the base identity, exact revision for remote artifacts, preprocessing,
  label mapping and relevant configuration. For a random local base, save its
  original weights so reload does not depend on recreating them from a seed.
- Reload into fresh model objects and verify logits within a stated numerical
  tolerance on fixed inputs. Verify this in a fresh process during validation.
- Include an understandable missing-base or incompatible-configuration failure.
  Never overwrite the only saved copy to demonstrate a failure.
- If demonstrating training resume, actually restore training state and continue
  a step. Otherwise label it as an explanation, not a verified resume example.

## Completion and handoff

For each notebook, validate its Marimo structure and execute the small offline
path from a clean state. Also verify the documented interactive workflow, including
run controls, a changed input and the intentional failure. Gated cells skipped in
a script run do not count as having tested training or saving.

Use meaningful checks for format round-trips, split leakage, frozen parameters
and reload equivalence. Do not create tests that merely assert notebook prose or
repeat implementation constants. Check relevant changed Python files with Ruff.
Run `uv run python scripts/check_book.py` and render the affected Quarto content
when Quarto is available. Check links and source availability in the rendered book.

Report files delivered, exact commands run, observed results, and anything not
verified with its reason. Separate offline mechanism demonstrations from any
pretrained experiments. Do not call the work complete while samples are empty,
contain TODO implementations, or claim measurements that were not executed.

Official starting points:

- Marimo: <https://docs.marimo.io/getting_started/quickstart/>
- Datasets: <https://huggingface.co/docs/datasets/>
- Transformers: <https://huggingface.co/docs/transformers/>
- PEFT: <https://huggingface.co/docs/peft/>
