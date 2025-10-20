# Variables
PYTHON ?= python
UV ?= uv
MAIN := main.py
RESULTS_DIR := results
REQ_FILE := requirements.txt

.PHONY: help export-req download analyze install sync test clean run show-req

help:
	@echo "Available targets:"
	@echo "  sync         - Sync dependencies from pyproject using uv"
	@echo "  export-req   - Export current environment to $(REQ_FILE)"
	@echo "  download     - Download data"
	@echo "  analyze      - Analyze data"
	@echo "  run          - Run main script (no args)"
	@echo "  test         - Run pytest (if installed)"
	@echo "  clean-result - Remove generated Results"
	@echo "  clean-data   - Remove generated download data"

sync:
	$(UV) sync

export-req:
	$(UV) pip freeze --hash > $(REQ_FILE)
	@echo "Exported dependencies to $(REQ_FILE)"

download:
	$(PYTHON) $(MAIN) --download

analyze:
	$(PYTHON) $(MAIN) --analyze

run:
	$(PYTHON) $(MAIN)

test:
	@echo "Running tests..."
	@$(PYTHON) -m pytest -q || echo "pytest not installed or tests failed."

clean-result:
	@echo "Cleaning opportunity result files..."
	@rm -rf ./results
	@echo "Done."

clean-data:
	@echo "Cleaning opportunity result files..."
	@rm -rf ./data
	@echo "Done."
