# The single definition of "this code is good". CI, Claude and you all run `make check`.
# In a new project, replace the four stub recipes with your stack's commands, e.g.
#   TypeScript: npm ci | npx prettier --check . | npx eslint . && npx tsc --noEmit | npm test
#   Python:     uv sync | uv run ruff format --check . | uv run ruff check . && uv run mypy . | uv run pytest
.PHONY: setup check format-check lint test

setup:
	@echo "::warning::'make setup' is not configured yet"

check: format-check lint test

format-check:
	@echo "::warning::'make format-check' is not configured yet"

lint:
	@echo "::warning::'make lint' is not configured yet (include type checking)"

test:
	@echo "::warning::'make test' is not configured yet"
