# Book brief

## Working title

*Hugging Face for Humans*

## Subtitle

*A Software Engineer's Guide to Choosing, Evaluating, Fine-Tuning and Shipping Open Models*

## Author

Jonathan Atiene

## Reader

A software engineer who can use a terminal, read Python and build an API, but does not yet have a dependable mental model of open-source AI or the Hugging Face ecosystem.

The reader does not need a machine-learning degree. They do need enough programming experience to run and debug examples.

## Reader's starting problem

The reader can copy a pipeline example but cannot confidently answer:

- Which model should I use?
- What does this model card leave out?
- Can I run this on my hardware?
- May I use it in my product?
- Should I prompt, retrieve, fine-tune or change models?
- How do I know whether the resulting system is good enough?
- What must surround the model before users can depend on it?

## Promise

By the final chapter, the reader can choose, run, adapt, evaluate and ship a small open-model application—and explain the trade-offs behind every major decision.

## Distinctive argument

The book does not treat Hugging Face as a catalogue of APIs. It treats the ecosystem as a sequence of engineering decisions.

The repeated movement is:

```text
Task → Constraints → Artifact → Experiment → Evaluation → System → Feedback
```

## Positioning

This book sits between introductory documentation and advanced machine-learning texts.

It is:

- more opinionated than API documentation;
- more accessible than a research text;
- more evidence-driven than a collection of recipes;
- more concerned with production judgment than model novelty.

## Content principles

1. Begin with the reader's decision.
2. Define terms when they first appear.
3. Show the mechanism with a diagram.
4. Make the mechanism observable with runnable code.
5. Include the failure, not only the happy path.
6. Separate measurement from interpretation.
7. State what remains uncertain.
8. End with a reusable decision rule.

## Scope for version 0.1

- Getting started with Hugging Face and understanding the Hub.
- Exploring models, datasets, Spaces, community resources and open-source libraries.
- Using models across text, image, audio and multimodal tasks.
- Working with datasets, fine-tuning, PEFT and evaluation.
- Building and deploying applications and agents.
- Completing one multimodal capstone project.
- Sharing work through repositories, cards, profiles and community collaboration.
- Choosing a continued learning path.

## Explicitly outside version 0.1

- A complete transformer mathematics course.
- Training a foundation model from scratch.
- Distributed multi-node training.
- Exhaustive coverage of every model, dataset or library.
- A survey of every agent framework beyond Smolagents.
- Enterprise procurement guidance.
- A full MLOps platform.
- A second-brain implementation.
- Duplicating every example in Python and JavaScript.

## Success signals after publication

- Target readers complete the examples.
- Readers use the decision templates in real projects.
- Technical reviewers find no material reproducibility errors.
- External engineers cite, discuss or improve the work.
- The book creates invitations for technical talks, workshops or collaboration.
