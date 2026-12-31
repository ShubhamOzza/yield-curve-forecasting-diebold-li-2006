# Research log

One entry per commit, mistakes included.

## 1. Pre-registration (config.yaml, targets and the proposal)

Wrote docs/proposal.md, config.yaml and paper/targets.json before fitting any model. Tables 1 to 7 of Diebold and
Li (2006) were read into targets.json by tools/extract_targets.py from the text of the authors' posted PDF, so no
cell was typed by hand.

The paper's yields are unsmoothed Fama-Bliss data from CRSP, which I cannot publish and could not find in public
form. Liu and Wu (2021) yields are built from the same CRSP quotes and are free. One disclosure: before writing
config.yaml I loaded the Liu-Wu file and compared its 1985-2000 means and standard deviations with Table 1 to see
whether it could stand in (3-month mean 5.647 against 5.630, 10-year 7.345 against 7.254). I fitted nothing and
looked at nothing else.

Two things in the paper I had to decide on: whether "1994:1 through 2000:12" means forecast origins or targets
(origins, with targets inside the sample), and whether Table 7 tests at 10% (its note) or 5% (the text on p.360).
I go with the note.
