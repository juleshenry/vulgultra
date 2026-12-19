#!/bin/bash
# Build vulgultra-paper.pdf: LuaLaTeX (for Unicode IPA), BibTeX, then two
# more passes for references.
cd "$(dirname "$0")" || exit 1
export PATH="/Library/TeX/texbin:$PATH"
set -e
lualatex -interaction=nonstopmode -halt-on-error vulgultra-paper.tex
bibtex vulgultra-paper
lualatex -interaction=nonstopmode -halt-on-error vulgultra-paper.tex
lualatex -interaction=nonstopmode -halt-on-error vulgultra-paper.tex
