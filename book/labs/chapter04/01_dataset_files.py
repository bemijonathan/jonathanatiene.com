# /// script
# requires-python = ">=3.11"
# dependencies = ["marimo==0.24.2", "pyarrow>=22"]
# ///

import marimo

__generated_with = "0.24.2"
app = marimo.App(width="medium", app_title="Anatomy of a Dataset · Chapter 4")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # Anatomy of a Dataset
    **Hugging Face for Humans · Chapter 4 · Code Companion 01**

    A support ticket arrives. We want to send it to the right queue.
    Before choosing a model, we need to understand the examples we will give it.

    **Our question:** what does a dataset file contain, and which parts actually
    teach a model to route a ticket?

    Work through the lesson: **inspect a record → identify its role → compare
    files → catch a mistake**. Change the controls and watch the results update.

    <details><summary>Before you begin</summary>

    Basic Python is enough. No GPU, account, API key or model download is needed.
    A laptop with a modern browser is the intended minimum; memory use has not
    been benchmarked. Allow about 10 minutes for the lesson (an estimate).
    The eight fictional records are embedded below; no external dataset is fetched.
    A web launch downloads the Python runtime and packages on first use; transfer
    size depends on your browser cache and is not yet measured.

    Expected result: inspect eight records, recover identical records from three
    formats, and detect a deliberately invalid record. Nothing trains a model.
    File downloads and local saving happen only when you request them.
    Close the tab to discard browser memory; delete only the generated
    `book/artifacts/chapter04/dataset-files/` directory to clean up local exports.

    </details>
    """)
    return


@app.cell
def _():
    import csv
    import io
    import json
    import sys
    from pathlib import Path

    # Fictional, hand-authored teaching data: not actual customer messages.
    # Keep this inline fixture so the exported lesson needs no data server.
    tickets = [
        {
            "ticket_id": "001",
            "conversation_id": "c01",
            "message": "My password reset link has expired.",
            "queue": "account_access",
        },
        {
            "ticket_id": "002",
            "conversation_id": "c01",
            "message": "The replacement link is also not working.",
            "queue": "account_access",
        },
        {
            "ticket_id": "003",
            "conversation_id": "c02",
            "message": "I was charged twice for this month's plan.",
            "queue": "billing",
        },
        {
            "ticket_id": "004",
            "conversation_id": "c03",
            "message": "Please send the invoice for our renewal.",
            "queue": "billing",
        },
        {
            "ticket_id": "005",
            "conversation_id": "c04",
            "message": "The reporting page returns an error when I open it.",
            "queue": "technical",
        },
        {
            "ticket_id": "006",
            "conversation_id": "c05",
            "message": "Could you add a weekly report by email?",
            "queue": "feature",
        },
        {
            "ticket_id": "007",
            "conversation_id": "c06",
            "message": "We upgraded yesterday, but nobody can open reporting.",
            "queue": "technical",
        },
        {
            "ticket_id": "008",
            "conversation_id": "c07",
            "message": "Can we have a dark theme in the dashboard?",
            "queue": "feature",
        },
    ]
    queues = ["account_access", "billing", "technical", "feature"]
    return Path, csv, io, json, queues, sys, tickets


@app.cell(hide_code=True)
def _(mo, tickets):
    mo.vstack(
        [
            mo.md("""
        ## 1. A dataset is a collection of examples

        Each **record** below is one ticket. A **column** names a field present
        in each record. Its **type** tells us what kind of value belongs there.
        In dataset libraries, a feature schema describes these fields and types.

        These eight examples teach the mechanics. They are too small and too
        artificial to establish how well a real support system would perform.
        """),
            mo.ui.table(
                tickets,
                selection=None,
                pagination=False,
                wrapped_columns=["message"],
                label="Eight fictional support tickets",
            ),
        ]
    )
    return


@app.cell
def _(mo, tickets):
    ticket_picker = mo.ui.dropdown(
        [record["ticket_id"] for record in tickets], value="001", label="Inspect ticket"
    )
    ticket_picker
    return (ticket_picker,)


@app.cell
def _(json, mo, ticket_picker, tickets):
    selected_record = next(row for row in tickets if row["ticket_id"] == ticket_picker.value)
    mo.vstack(
        [
            mo.md(f"### Ticket {selected_record['ticket_id']}"),
            mo.md(f"```json\n{json.dumps(selected_record, indent=2)}\n```"),
            mo.md("""
        | Field | Role in this task | Why keep it? |
        |---|---|---|
        | `message` | Input | The text the classifier will read. |
        | `queue` | Target / label | The answer assigned by an annotator. |
        | `ticket_id` | Metadata | Trace a prediction back to its record. |
        | `conversation_id` | Metadata | Keep related messages together when splitting data. |

        “Input” is a role, not a file type. For this task we choose `message`
        as the input and `queue` as the target; metadata is kept out of the model.
        """),
            mo.callout(
                "Ticket 007 is ambiguous: a billing change may have caused an access or technical "
                "problem. Its chosen label is an annotation decision, not an unquestionable fact."
                if selected_record["ticket_id"] == "007"
                else "Try ticket 007 for an ambiguous label, or compare 001 and 002: "
                "they share a conversation, and the second message needs context.",
                kind="info",
            ),
        ]
    )
    return (selected_record,)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 2. A repository gives the files context

    A dataset repository on the Hub can contain documentation and several data
    files. This is an **illustrative layout**, not an uploaded repository:

    ```text
    support-tickets/
    ├── README.md             ← dataset card: origin, fields, labels, limitations
    └── data/
        ├── train.parquet     ← examples used to learn parameters
        ├── validation.parquet ← examples used to choose settings
        └── test.parquet      ← held-out examples for the final evaluation
    ```

    **Repository → file → record → field → training input**

    `support-tickets → train.parquet → ticket 001 → message → tokenizer → model`

    The label takes a separate path into the training objective. The dataset card
    explains the files; it is not itself a table of training examples. A filename
    alone does not guarantee a correct split or tell a loader every field's meaning.
    We will build and check actual splits in the next lesson.
    """)
    return


@app.cell
def _(csv, io, json, tickets):
    # These operations encode the same records in memory; they do not save files.
    csv_buffer = io.StringIO(newline="")
    csv_writer = csv.DictWriter(csv_buffer, fieldnames=list(tickets[0]))
    csv_writer.writeheader()
    csv_writer.writerows(tickets)
    csv_bytes = csv_buffer.getvalue().encode("utf-8")
    jsonl_bytes = ("\n".join(json.dumps(record) for record in tickets) + "\n").encode("utf-8")

    csv_records = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8"))))
    jsonl_records = [json.loads(line) for line in jsonl_bytes.decode("utf-8").splitlines()]
    assert csv_records == tickets
    assert jsonl_records == tickets
    return csv_bytes, csv_records, jsonl_bytes, jsonl_records


@app.cell
def _():
    import pyarrow as pa
    import pyarrow.parquet as pq

    return pa, pq


@app.cell
def _(io, pa, pq, tickets):
    # Declare the intended schema instead of relying on type inference.
    schema = pa.schema([(field, pa.string()) for field in tickets[0]])
    arrow_table = pa.Table.from_pylist(tickets, schema=schema)
    parquet_buffer = io.BytesIO()
    pq.write_table(arrow_table, parquet_buffer, compression="NONE")
    parquet_bytes = parquet_buffer.getvalue()
    restored_table = pq.read_table(io.BytesIO(parquet_bytes), use_threads=False)
    parquet_records = restored_table.to_pylist()
    assert parquet_records == tickets
    assert restored_table.schema == schema
    return parquet_bytes, parquet_records, restored_table


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 3. Same examples, different files

    **CSV** stores text in rows separated by delimiters. Our `csv.DictReader`
    returns strings, preserving ticket ID `001`. Other loaders may infer numbers
    and turn it into `1`; choose a schema deliberately.

    **JSONL** stores one JSON object per line. JSON distinguishes strings, numbers,
    booleans and null, but does not enforce a shared schema across records.

    **Parquet** is a binary, column-oriented format with a stored schema. Here all
    four columns are explicitly strings. Binary bytes are not meant to be read
    like prose: use a reader to inspect the schema and records.

    Change the format below. The records should stay the same. These tiny file
    sizes describe only this uncompressed example; they are not a performance
    benchmark or a reason to choose a format for a large dataset.
    """)
    return


@app.cell
def _(mo):
    format_picker = mo.ui.radio(["CSV", "JSONL", "Parquet"], value="CSV", label="File format")
    format_picker
    return (format_picker,)


@app.cell
def _(
    csv_bytes,
    csv_records,
    jsonl_bytes,
    jsonl_records,
    parquet_bytes,
    parquet_records,
    restored_table,
):
    formats = {
        "CSV": {
            "data": csv_bytes,
            "records": csv_records,
            "suffix": "csv",
            "schema": "No stored schema. This reader returns every field as a string.",
        },
        "JSONL": {
            "data": jsonl_bytes,
            "records": jsonl_records,
            "suffix": "jsonl",
            "schema": "Per-value JSON types; each value in this fixture is a string.",
        },
        "Parquet": {
            "data": parquet_bytes,
            "records": parquet_records,
            "suffix": "parquet",
            "schema": str(restored_table.schema),
        },
    }
    return (formats,)


@app.cell
def _(format_picker, formats, mo, tickets):
    chosen_format = formats[format_picker.value]
    _preview = (
        chosen_format["data"][:64].hex(" ")
        if format_picker.value == "Parquet"
        else chosen_format["data"].decode("utf-8")
    )
    mo.vstack(
        [
            mo.md(f"### {format_picker.value}: {len(chosen_format['data']):,} bytes"),
            mo.md(
                "First 64 bytes, shown as hexadecimal:"
                if format_picker.value == "Parquet"
                else "File contents:"
            ),
            mo.md(f"```text\n{_preview}\n```"),
            mo.md(f"**Schema:**\n\n```text\n{chosen_format['schema']}\n```"),
            mo.callout(
                f"Round-trip passed: all {len(tickets)} records match the originals. "
                "Ticket ID 001 is still a string.",
                kind="success",
            ),
            mo.ui.table(
                chosen_format["records"],
                selection=None,
                pagination=False,
                wrapped_columns=["message"],
                label="Records read back from this format",
            ),
            mo.download(
                chosen_format["data"],
                filename=f"support_tickets.{chosen_format['suffix']}",
                label="Download this dataset file",
            ),
        ]
    )
    return (chosen_format,)


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 4. A readable file can still contain a bad example

    Successfully parsing JSON does not make a record suitable for training.
    Change the condition below. Our small validator checks required fields,
    string types, empty values and allowed labels. It cannot judge whether a
    correctly spelled label is the *right* label for a message.
    """)
    return


@app.cell
def _(queues):
    def validate_record(record):
        errors = []
        for field in ("ticket_id", "conversation_id", "message", "queue"):
            if field not in record:
                errors.append(f"{field}: required field is missing.")
            elif not isinstance(record[field], str):
                errors.append(f"{field}: expected a string, got {type(record[field]).__name__}.")
            elif not record[field].strip():
                errors.append(f"{field}: must not be empty.")
        if isinstance(record.get("queue"), str) and record["queue"] not in queues:
            errors.append(f"queue: unknown label {record['queue']!r}; choose one of {queues}.")
        return errors

    return (validate_record,)


@app.cell
def _(mo):
    failure_picker = mo.ui.radio(
        ["Valid record", "Missing message", "Numeric ticket ID", "Unknown queue", "Empty message"],
        value="Missing message",
        label="Record condition",
    )
    failure_picker
    return (failure_picker,)


@app.cell
def _(failure_picker, json, mo, selected_record, validate_record):
    candidate = dict(selected_record)
    if failure_picker.value == "Missing message":
        candidate.pop("message")
    elif failure_picker.value == "Numeric ticket ID":
        candidate["ticket_id"] = int(candidate["ticket_id"])
    elif failure_picker.value == "Unknown queue":
        candidate["queue"] = "urgent"
    elif failure_picker.value == "Empty message":
        candidate["message"] = " "
    validation_errors = validate_record(candidate)
    mo.vstack(
        [
            mo.md(f"```json\n{json.dumps(candidate, indent=2)}\n```"),
            mo.callout(
                "\n\n".join(validation_errors)
                if validation_errors
                else "Schema validation passed. Label quality still needs review.",
                kind="warn" if validation_errors else "success",
            ),
        ]
    )
    return candidate, validation_errors


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 5. Keep a copy and explain it

    The download above saves the selected format to your browser's download
    location. When running with local Python, the button below also writes all
    three formats and a small dataset card to the book's artifacts directory.
    Each click creates a new export folder, preserving earlier exports.

    **What did we establish?** The records survived these format conversions,
    and our validator catches some structural mistakes. We have not established
    correct labels, representative coverage, safe splits or model accuracy.

    Before training, be able to point to **one input, its target, its provenance
    and the rule that decides whether it belongs in the dataset**.
    """)
    return


@app.cell
def _(mo, sys):
    save_files = mo.ui.run_button(
        label="Save all formats locally", disabled=sys.platform == "emscripten"
    )
    mo.vstack(
        [
            save_files,
            mo.md(
                "Browser-only mode: use the download above. Local artifact saving is disabled."
                if sys.platform == "emscripten"
                else "No local files are written until you click."
            ),
        ]
    )
    return (save_files,)


@app.cell
def _(Path, formats, mo, save_files, sys, tickets):
    mo.stop(not save_files.value or sys.platform == "emscripten")
    import tempfile

    output_root = Path(mo.notebook_dir()).parents[1] / "artifacts/chapter04/dataset-files"
    output_root.mkdir(parents=True, exist_ok=True)
    export_dir = Path(tempfile.mkdtemp(prefix="export-", dir=output_root))
    for _format in formats.values():
        (export_dir / f"support_tickets.{_format['suffix']}").write_bytes(_format["data"])
    (export_dir / "README.md").write_text(
        "# Fictional support tickets\n\n"
        f"{len(tickets)} hand-authored teaching records from Code Companion 01. "
        "No customer data or external dataset.\n\n"
        "All three data files contain the same records; they are alternative encodings, "
        "not separate train/validation/test splits.\n\n"
        "Input: message. Target: queue. Metadata: ticket_id, conversation_id. "
        "All fields are strings. Labels: account_access, billing, technical, feature.\n\n"
        "Limitations: tiny synthetic sample; ambiguous labels; related conversations; "
        "no claim of representative coverage or suitability for production training.\n",
        encoding="utf-8",
    )
    mo.md(
        f"Saved to `{export_dir}`:\n\n```text\n"
        + "\n".join(sorted(path.name for path in export_dir.iterdir()))
        + "\n```"
    )
    return (export_dir,)


if __name__ == "__main__":
    app.run()
