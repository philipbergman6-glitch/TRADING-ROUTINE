# make demo: recorded LLM proposals replayed offline through the real gates.
# No dependencies beyond Python 3.11+, no network, no credentials.

# The first Python 3.11+ found: the project venv, then python3.13 .. python3.
PYTHON ?= $(shell for p in .venv/bin/python python3.13 python3.12 python3.11 python3; do \
	command -v $$p >/dev/null 2>&1 && $$p -c "import sys; sys.exit(sys.version_info < (3, 11))" 2>/dev/null \
	&& { echo $$p; break; }; done)

.PHONY: demo brain-vault

demo:
	@test -n "$(PYTHON)" || { echo "make demo needs Python 3.11+ (set PYTHON=...)"; exit 1; }
	@$(PYTHON) scripts/demo.py

# The Fund Brain as an Obsidian vault (docs/brain/vault): rebuild the index it
# reads, then the vault. Open it in Obsidian with "Open folder as vault".
brain-vault:
	@test -n "$(PYTHON)" || { echo "make brain-vault needs Python 3.11+ (set PYTHON=...)"; exit 1; }
	@$(PYTHON) scripts/build_brain_index.py
	@$(PYTHON) scripts/build_brain_vault.py
