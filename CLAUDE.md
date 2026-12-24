# Working in this repository

## PDFs of the physics notes

The notes are LaTeX: `docs/physics/physics.tex` (dead leg) and `docs/physics/water_hammer_physics.tex` (water hammer).

When a PDF is asked for, or a note's source changes, build it. Cloud sessions start without LaTeX, so "LaTeX isn't
installed" is never the answer: install it, which takes a few minutes, and carry on.

```bash
apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends \
  latexmk texlive-latex-extra texlive-fonts-recommended texlive-fonts-extra texlive-science \
  texlive-bibtex-extra fonts-roboto-unhinted
cd docs/physics
latexmk -pdf -interaction=nonstopmode water_hammer_physics.tex
pdflatex -interaction=nonstopmode physics.tex && pdflatex -interaction=nonstopmode physics.tex  # no BibTeX: latexmk fails here
```

Redraw the water hammer figures first if the model changed: `pip install altair vl-convert-python pandas`, then
`python docs/physics/figures.py`. Without the Roboto font the figures lose all their text, with no error. Look at the
finished pages before sending the PDF, and commit it with its source.
