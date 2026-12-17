"""Only planning files and the template itself may pass before stack setup."""
import subprocess
from pathlib import PurePosixPath

INFRA = {
    "Makefile", "LICENSE", "AGENTS.md", "CLAUDE.md", "README.md", "START_HERE.md", ".gitignore",
    ".github/workflows/start.yml", ".github/workflows/claude-review.yml", ".github/workflows/ci.yml",
    ".github/pull_request_template.md", ".github/ISSUE_TEMPLATE/feature.md",
    "scripts/pipeline.py", "scripts/template_guard.py", "scripts/test_template.py",
    ".github/workflows/security.yml", ".github/dependabot.yml",
    "scripts/bootstrap_repo.sh", "scripts/bootstrap_repo.py", "scripts/test_bootstrap.py",
    "specs/.gitkeep",
}


def allowed(name):
    path = PurePosixPath(name)
    if name in INFRA:
        return True
    if path.parts[0] == "specs":
        # Spec Kit plans can add data models and API contracts next to the spec.
        return path.suffix in {".md", ".yaml", ".yml", ".json"}
    if path.parts[0] in ("docs", "prompts"):
        return path.suffix == ".md"
    if name.startswith((".agents/skills/", ".claude/skills/")):
        return path.name == "SKILL.md"
    if name.startswith(".specify/scripts/bash/"):
        return path.name in {
            "check-prerequisites.sh", "common.sh", "create-new-feature.sh",
            "markdown_sections.py", "resolve-template.sh", "setup-plan.sh", "setup-tasks.sh",
        }
    return name.startswith(".specify/") and path.suffix in {".md", ".json", ".yml", ".gitignore"} or name == ".specify/.gitignore"


if __name__ == "__main__":
    files = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
    if any(name and not allowed(name) for name in files):
        raise SystemExit("Project files detected. Configure setup, formatting, lint/types and tests in Makefile.")
    print("Template checks passed. No application tests configured yet.")
