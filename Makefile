.PHONY: install parse match-v0 match-s1 mapa slides

PYTHON ?= python3

install:
	$(PYTHON) -m pip install -e ".[figures]"

parse:
	$(PYTHON) -m ofb_bian.procesar_openapi

match-v0:
	$(PYTHON) -m ofb_bian.matching_v0

match-s1:
	$(PYTHON) -m ofb_bian.matching_s1

mapa:
	$(PYTHON) -m ofb_bian.mapa_ofb_bian

slides:
	cd docs/slides && latexmk -pdf -interaction=nonstopmode Piloto_OFB_BIAN_slides.tex
