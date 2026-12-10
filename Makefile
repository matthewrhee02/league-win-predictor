PYTHON3 = python3
PYTHON = .venv/bin/python

.PHONY: all install build run validate models plots final expanded test

all: run

install:
	$(PYTHON3) -m venv .venv
	if [ "$$(uname -s)" = "Darwin" ]; then brew list --versions libomp || brew install libomp; fi
	$(PYTHON) -m pip install -r requirements.txt

build: install
	$(PYTHON) -m compileall -q src

run: build
	$(MAKE) test
	$(MAKE) validate
	$(MAKE) models
	$(MAKE) final
	$(MAKE) expanded
	$(MAKE) plots

validate:
	$(PYTHON) src/validate_data.py
	$(PYTHON) src/validate_expanded.py

models:
	$(PYTHON) src/gold_baseline.py
	$(PYTHON) src/gold_only_model.py
	$(PYTHON) src/logistic_model.py
	$(PYTHON) src/random_forest.py
	$(PYTHON) src/xgboost_model.py

final:
	$(PYTHON) src/final_test.py

expanded:
	$(PYTHON) src/expanded_models.py
	$(PYTHON) src/compare_expanded.py

plots:
	MPLBACKEND=Agg $(PYTHON) src/plot_results.py
	MPLBACKEND=Agg $(PYTHON) src/plot_gold_data.py
	MPLBACKEND=Agg $(PYTHON) src/feature_importance.py
	MPLBACKEND=Agg $(PYTHON) src/plot_final_results.py
	$(PYTHON) src/interactive_gold.py
	MPLBACKEND=Agg $(PYTHON) src/plot_expanded.py

test:
	$(PYTHON) -m unittest discover -s tests -v