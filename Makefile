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
