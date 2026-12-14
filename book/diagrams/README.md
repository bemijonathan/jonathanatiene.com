# Diagram system

Diagrams must explain relationships that prose alone would make difficult to follow.

## Use Mermaid for

- pipelines;
- sequences;
- state transitions;
- small architecture diagrams;
- decision flows.

Store large definitions as `.mmd` files in `diagrams/source` and include them from a chapter.

## Use Graphviz for

- dense dependency graphs;
- model or dataset relationship graphs;
- layouts where edge structure is the main information.

Store definitions as `.dot` files in `diagrams/source`.

## Use Excalidraw for

- conceptual sketches;
- human-centred illustrations;
- diagrams where an intentionally informal visual helps understanding.

Commit both the editable `.excalidraw` source and exported SVG.

## Figure checklist

- The figure makes one claim.
- Labels remain readable on a phone and in PDF.
- Colours are not the only way information is distinguished.
- The chapter introduces the figure before it appears.
- The caption explains why the figure matters.
- Alternative text communicates the relevant relationship.
- The editable source is committed.

## Planned version 0.1 figures

| Chapter | Figure |
|---|---|
| 1 | Hugging Face ecosystem map |
| 1 | Anatomy of a model repository |
| 2 | Constraint-first model funnel |
| 2 | Quality, latency and cost trade-off |
| 3 | Download, cache, load and inference sequence |
| 3 | Python, Node and browser deployment shapes |
| 4 | Prompt, retrieval, tools, fine-tuning and replacement ladder |
| 4 | Dataset provenance chain |
| 5 | Evaluation pyramid |
| 5 | Release decision matrix |
| 6 | Complete model harness |
| 6 | Evaluation-gated update sequence |
