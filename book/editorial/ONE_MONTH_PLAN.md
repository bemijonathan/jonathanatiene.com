# One-month writing plan

## Definition of the month

Twenty focused working days. The target is a technically complete version 0.1, followed by public iteration.

Recommended commitment: two focused hours on weekdays and one longer review block each weekend.

## Daily rhythm

### Writing block

- Re-read the reader outcome.
- Write 800–1,500 new words or revise one complete section.
- Stop when the day's promised section is complete.

### Engineering block

- Run the example.
- Capture versions, hardware, inputs and outputs.
- Record failures instead of hiding them.

### Closing block

- Run `make check`.
- Move unrelated ideas to `BACKLOG.md`.
- Write the next physical action at the top of the working notes.

## Week 1 — Map and selection

### Outcome

The reader understands the ecosystem and can defend a model shortlist.

### Work

- Day 1: write the raw preface and approve the book promise.
- Day 2: draft Chapter 1 opening and mental model.
- Day 3: build and document Lab 1.
- Day 4: draft Chapter 2 argument and model-card method.
- Day 5: build the three-model comparison harness.
- Weekend: revise Chapters 1–2 and review all diagrams.

## Week 2 — Local execution

### Outcome

The reader can run a small model locally and understand the runtime choice.

### Work

- Day 6: draft the Python execution path.
- Day 7: make the Python example reproducible.
- Day 8: draft the JavaScript execution path.
- Day 9: run the comparison and capture measurements.
- Day 10: finish Chapter 3 and its decision table.
- Weekend: clean-machine test of both paths.

## Week 3 — Data, adaptation and evaluation

### Outcome

The reader can prepare data, run a small adaptation experiment and test behaviour.

### Work

- Day 11: draft the intervention ladder.
- Day 12: build the dataset pipeline.
- Day 13: run and document the PEFT experiment.
- Day 14: draft the evaluation argument.
- Day 15: build the evaluation harness.
- Weekend: compare base and adapted behaviour; revise Chapters 4–5.

## Week 4 — Capstone and release

### Outcome

The reader can follow the complete path from model card to a small observable application.

### Work

- Day 16: define and scaffold the capstone.
- Day 17: connect the model and application interface.
- Day 18: add validation, observation and human control.
- Day 19: execute every lab; repair broken instructions.
- Day 20: render the beta release and send it to reviewers.
- Weekend: triage feedback and publish version 0.1.

## Scope-control rules

- Six chapters only.
- One capstone only.
- One canonical Python route.
- One focused JavaScript comparison.
- New topics enter the backlog.
- A chapter cannot grow until its required example works.
- Design polish cannot replace technical review.

## Weekly review

Answer every Sunday:

1. Which promised reader outcome now works?
2. Which code did we execute from a clean environment?
3. Which claims still need primary evidence?
4. What work looked productive but did not advance the release?
5. What is the single most important outcome for next week?

