# Institutional Coupling Lab

*An open exploration of freedom, resilience and regenerative societies.*

**How might we organise our interdependence so that meeting everyone's needs expands everyone's freedom?**

When someone loses a job, does that stay a money problem, or does it spread into their housing, health and sense of possibility? That depends less on the person than on how institutions are wired together: what is tied to what. This project builds small simulated societies to study that wiring, and how different rules spread or absorb hardship.

It is an evolving, openly documented inquiry, not a finished theory. Many numbers are fitted to Swedish figures and real trials, others are guesses. The results show how mechanisms behave, not how any real country works.

Website: https://bjornkennethholmstrom.github.io/coupling-lab/. New here? [What we think we know](https://bjornkennethholmstrom.github.io/coupling-lab/findings) says what still stands, what we have changed our minds about, and what fell.

## What's here

| Folder | What it holds |
|---|---|
| `model/` | The Python simulation, one small file per theme (start with `GUIDE.md`), older versions in `archive/`, and `DESIGN_LOG.md`: every assumption, measurement choice and bug found |
| `results/` | Each version's tables (`*_results.txt`) and figures |
| `journal/dialogue/` | The conversation the project grew out of, between Björn, ChatGPT, DeepSeek and Claude, numbered in order |
| `site/` | The website (SvelteKit + Tailwind), published with GitHub Pages |

## Running the model

Python 3.10 or later, with numpy and matplotlib. `requirements.txt` has the versions we check with.

```
pip install -r requirements.txt
cd model
python3 try_it.py             # a small script to play with
python3 tests.py              # does the model still do what it should? (GitHub runs this, too)
python3 run.py --jobs 16      # which conclusions survive if our numbers are wrong?
```

`model/measure_coupling.py` can be used without the model: it measures, in any table of people, times and areas of life, how far trouble in one area goes together with later trouble in others.

`tests.py` also runs `check.py`, which compares the model with v0.6.2 in `archive/`, so keep that folder. Outputs are written next to the script; move the ones you want to keep into `results/<version>/`.

## Sister project: Polarity Lab

[Polarity Lab](https://github.com/BjornKennethHolmstrom/polarity-lab) studies small synthetic mechanisms of competing needs and productive interdependence. [CP-01 — Shared conceptual foundations](https://github.com/BjornKennethHolmstrom/polarity-lab/blob/main/research/CP-01.md) compares the labs and proposes common methods for distinguishing structural constraints, avoidable allocation losses and transferred burdens. The two projects keep their separate models and research histories.

## Contributing

Challenges to assumptions are the most valuable contribution. Open an issue naming the assumption (each has an ID in `model/DESIGN_LOG.md`, e.g. A54) and what evidence or reasoning would change it.

## Licence

- **Code** (the model, and the code of the website): [AGPL-3.0-or-later](LICENSE). You may use, change and share it. If you share a changed version, or let others use one over the internet, its code has to be open under the same licence.
- **Texts, figures, result tables and the dialogue**: [CC BY-SA 4.0](LICENSE-CC-BY-SA-4.0.txt). You may use, change and share them if you say where they come from and share what you make under the same licence.
- Figures taken from other studies and from Statistics Sweden keep the terms of their sources, which `model/DESIGN_LOG.md` names.

How to cite: see [`CITATION.cff`](CITATION.cff).
