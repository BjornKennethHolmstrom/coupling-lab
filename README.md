# Institutional Coupling Lab

*An open exploration of freedom, resilience and regenerative societies.*

**How might we organise our interdependence so that meeting everyone's needs expands everyone's freedom?**

When someone loses a job, does that stay a money problem, or does it spread into their housing, health and sense of possibility? That depends less on the person than on how institutions are wired together: what is tied to what. This project builds small simulated societies to study that wiring, and how different rules spread or absorb hardship.

It is an evolving, openly documented inquiry, not a finished theory. The numbers come from invented parameters: they show how mechanisms behave, not how any real country works.

Website: https://bjornkennethholmstrom.github.io/coupling-lab/

## What's here

| Folder | What it holds |
|---|---|
| `model/` | The Python simulation, one small file per theme (start with `GUIDE.md`), older versions in `archive/`, and `DESIGN_LOG.md`: every assumption, measurement choice and bug found |
| `results/` | Each version's tables (`*_results.txt`) and figures |
| `journal/dialogue/` | The conversation the project grew out of, between Björn, ChatGPT, DeepSeek and Claude, numbered in order |
| `site/` | The website (SvelteKit + Tailwind), published with GitHub Pages |

## Running the model

Python 3.10 or later, with numpy and matplotlib.

```
cd model
python3 try_it.py             # a small script to play with
python3 check.py              # does the model still do what it should?
python3 run.py --jobs 16      # which conclusions survive if our numbers are wrong?
```

`check.py` compares the model with v0.6.2 in `archive/`, so keep that folder. Outputs are written next to the script; move the ones you want to keep into `results/<version>/`.

## Contributing

Challenges to assumptions are the most valuable contribution. Open an issue naming the assumption (each has an ID in `model/DESIGN_LOG.md`, e.g. A54) and what evidence or reasoning would change it.
