# Version 0.1 definition of done

The book is ready for beta publication only when every required item is true.

## Manuscript

- [ ] Preface explains the author's real reason for writing.
- [ ] All eight parts and 80 sections fulfil their stated reader outcomes.
- [ ] No author-draft comments remain in the release build.
- [ ] Important terms are defined on first use.
- [ ] Every chapter ends with a decision tool.
- [ ] Every chapter includes at least one realistic failure.

## Code

- [ ] Python environment is locked with `uv.lock`.
- [ ] JavaScript environment is locked with `pnpm-lock.yaml` if used.
- [ ] Every published command runs from the documented working directory.
- [ ] Every lab executes from a clean environment.
- [ ] Models, datasets and revisions are recorded.
- [ ] Hardware-sensitive instructions state their requirements.
- [ ] Expected outputs are included or described.
- [ ] Secrets and access tokens are absent from source and output.

## Evidence

- [ ] Material technical claims cite primary sources.
- [ ] Every source has an access date.
- [ ] Measurements state hardware, software, input and method.
- [ ] Measured facts are separated from author interpretation.
- [ ] Model and dataset licences are reviewed.

## Visuals

- [ ] Every figure has editable source.
- [ ] Every figure has a caption and is referenced in prose.
- [ ] Diagrams remain legible in HTML and PDF.
- [ ] Images have useful alternative text.
- [ ] No unlicensed image or brand asset is included.

## Review

- [ ] At least three software engineers test the setup.
- [ ] At least two AI practitioners review the technical claims.
- [ ] High-severity feedback is resolved or explicitly documented.
- [ ] The independent-publication disclaimer is visible.

## Build

- [ ] `make check` passes.
- [ ] HTML renders without errors.
- [ ] PDF renders without errors.
- [ ] Internal links and citations work.
- [ ] A version number and publication date are visible.
