.PHONY: setup check template-check format-check lint test

# Template mode. On first implementation replace setup and the three failing
# recipes, then set check: template-check format-check lint test (remove the guard).
setup:
	@python3 --version

check: template-check
	@python3 scripts/template_guard.py

template-check:
	@python3 -B -m unittest discover -s scripts -p 'test_*.py'

format-check lint test:
	@echo "::error::Configure $@ for the project stack" >&2
	@exit 1

# Bind Spec Kit to the approved M/L feature in this checkout, including fresh cloud sessions.
.PHONY: feature-check
feature-check:
	@test -n "$(FEATURE)" || { echo "Pass FEATURE=specs/<slug>"; exit 1; }
	@SPECIFY_FEATURE_DIRECTORY="$(FEATURE)" .specify/scripts/bash/check-prerequisites.sh --json --require-spec --require-tasks --include-tasks
