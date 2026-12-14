# Research and citation protocol

## Source priority

Use sources in this order:

1. Official Hugging Face documentation and repository source.
2. Original research paper.
3. Official model or dataset card.
4. Primary benchmark documentation.
5. Maintainer announcement or release note.
6. Reputable secondary explanation when primary material is insufficient.

Do not cite a search-result page, AI-generated summary or unsourced social post as technical authority.

## Source record

For every material claim, record:

```text
Claim:
Source title:
Author or organisation:
URL or DOI:
Publication date:
Access date:
Relevant section:
What the source directly supports:
What is the author's inference:
Version dependency:
Recheck before publication: yes/no
```

## Volatile facts

Recheck these during the final publication week:

- supported tasks and architectures;
- library APIs;
- installation commands;
- model licences and gating;
- pricing and hosted-service limits;
- browser and WebGPU support;
- benchmark leaderboards;
- hardware estimates;
- product and library names.

## Experimental claims

Every performance statement must include:

- date;
- hardware;
- operating system;
- relevant software versions;
- model and revision;
- dataset and revision;
- input size and number of runs;
- measurement method;
- raw result location;
- known limitations.
