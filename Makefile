# make demo: recorded LLM proposals replayed offline through the real gates.
# No dependencies beyond Python 3.11+, no network, no credentials.

# The first Python 3.11+ found: the project venv, then python3.13 .. python3.
PYTHON ?= $(shell for p in .venv/bin/python python3.13 python3.12 python3.11 python3; do \
	command -v $$p >/dev/null 2>&1 && $$p -c "import sys; sys.exit(sys.version_info < (3, 11))" 2>/dev/null \
	&& { echo $$p; break; }; done)

.PHONY: demo

demo:
	@test -n "$(PYTHON)" || { echo "make demo needs Python 3.11+ (set PYTHON=...)"; exit 1; }
	@$(PYTHON) scripts/demo.py

