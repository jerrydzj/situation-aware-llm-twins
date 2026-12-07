# Situation-aware LLM twins

[![Paper](https://img.shields.io/badge/paper-PDF-b31b1b)](https://github.com/jerrydzj/situation-aware-llm-twins/releases/download/paper/realtime-benchmark/2026-12-06/realtime-benchmark.pdf)
[![Preregistered on OSF](https://img.shields.io/badge/preregistered-OSF.IO%2FGH42N-blue)](https://osf.io/gh42n)
[![Preregistered on OSF](https://img.shields.io/badge/preregistered-OSF.IO%2FAHGKW-blue)](https://osf.io/ahgkw)
[![License: MIT](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)

LLM twins are language models given people's attributes and asked how those people would answer survey questions. Twins are typically conditioned on people's intrinsic attributes and evaluated on outcomes that depend mainly on these attributes, such as relatively stable sociopolitical attitudes. The studies in this repository also condition twins on external conditions, such as the state of the economy, and evaluate the twins on outcomes that depend on these conditions in addition to people's intrinsic attributes. Throughout, I compare twins with simple models. I call such twins situation-aware, after the human-factors term for perceiving the conditions around oneself and anticipating how they change.

## Latest paper

**[Comparing LLM Twins with Simple Models in Real-Time Forecasting](https://github.com/jerrydzj/situation-aware-llm-twins/releases/download/paper/realtime-benchmark/2026-12-06/realtime-benchmark.pdf)**<br>
6 December 2026 · [Release](https://github.com/jerrydzj/situation-aware-llm-twins/releases/tag/paper/realtime-benchmark/2026-12-06)

I test whether LLM twins and simple models differ in accuracy when forecasting monthly answer distributions from the University of Michigan Surveys of Consumers in real time. For each evaluation month, I select the best candidate model from each method, fit them, and forecast.

![Each evaluation month's loss for the twin pick, the simple model pick, and the naïve forecast](assets/realtime-monthly.png)

*Each evaluation month's loss for the twin pick, the simple model pick, and the naïve forecast at a publication lag of two months.*

- **Neither method was shown more accurate.** The twins' mean loss was 26% lower than the simple models', but the difference is not distinguishable from zero. Neither method beat the naïve forecast.
- **The difference came from two months.** The twins' lower mean loss can be almost entirely attributed to February and March 2025. In these two months, the simple models' confounded estimate of the effect of the president's party led them to forecast a sharp rise in optimism, whereas optimism fell in reality. The twins, by forecasting little change, did better.
- **The twins' relative accuracy rose with the publication lag, without statistical significance.** This pattern can also be almost entirely attributed to the same confound.

## Studies

Each study has a plan registered on OSF and frozen by a git tag, `prereg/<study>`.

| Study | Question | Plan | Write-up | Code |
|---|---|---|---|---|
| `realtime-benchmark` | LLM twins vs. simple models in real-time forecasting | [OSF](https://osf.io/gh42n), 22 November 2026 | [Paper](https://github.com/jerrydzj/situation-aware-llm-twins/releases/tag/paper/realtime-benchmark/2026-12-06) | `salt.realtime` |
| `mvp-twin` | LLM twins vs. simple models as conditions depart from the training data | [OSF](https://osf.io/ahgkw), 3 November 2026 | [Notebook 06](notebooks/06_mvp_twin_test.ipynb) | `salt.mvp` |

## Reproducing

### The paper

Every number and figure in the paper comes from files tracked in this repository. Rebuilding it needs neither the survey microdata nor a GPU, only Python 3.14, [uv](https://docs.astral.sh/uv/) and TeX Live:

```
uv venv --python 3.14 .venv
uv pip install -e '.[dev]'
papers/render realtime-benchmark
```

The draft appears in `papers/realtime-benchmark/build/`. At the tag `paper/realtime-benchmark/2026-12-06`, with the versions in `papers/realtime-benchmark/environment.txt`, `papers/render realtime-benchmark --release 2026-12-06` rebuilds the released PDF byte for byte.

### A study

1. **Data.** Download the survey microdata into `data/` as `data.csv` (`data/README.md` says where) and check its SHA-256: `realtime-benchmark` uses the release of 2026-11-21 and `mvp-twin` the release of 2026-10-15. Then install with `uv pip install -e '.[dev,twin]'` and build the clean table with `.venv/bin/python -m salt.data.clean`.
2. **Twins.** On a GPU with access to Llama 3.1 on Hugging Face (`scripts/gpu_setup.sh` prepares one): `.venv/bin/python -m salt.twin.run realtime <description> --months 202404-202407,202408-202602,202603-202609`.
3. **Scoring.** On a CPU machine (`scripts/cpu_setup.sh`): `.venv/bin/python -m salt.realtime.run <description> --twins <twin run folder> --workers 64`.

Each run writes a new folder in `experiments/realtime/` and records its commit and the SHA-256 of the data. The scoring run also checks the twins against the `mvp-twin` twin run, which needs that run's probabilities (not in git) and the release of 2026-10-15 as `data/data-2026-10-15.csv`. For `mvp-twin`, the docstrings of `salt.mvp.supervised`, `salt.twin.run` and `salt.mvp.twin_score` give the commands.

## Repository

```
src/salt/       shared modules (data, features, models, twins) and one package per study (mvp, realtime)
tests/          the tests of each module, at the matching path
experiments/    one folder per run, never changed; its run.json records the commit, data release and packages
papers/         the shared paper design and references, and one folder per paper
notebooks/      the work in the order it happened
docs/prereg/    each study's plan, frozen by its prereg/<study> tag, and the values entered on OSF
data/           the source, pull date and terms of every dataset
```

`AGENTS.md` sets the conventions for commits, notebooks and papers. A commit that changes a reported number is marked `!`, and `git log --oneline | grep '!:'` lists every correction.

## Licence and attribution

The code is MIT-licensed. The survey data is not included. The Surveys of Consumers license the microdata for research under CC BY-NC-ND, without the right to redistribute, and the twin prompts quote the questionnaire under its licence. Required attribution: Surveys of Consumers, Survey Research Center, University of Michigan. Copyright © 1946–2026 The Regents of the University of Michigan.
