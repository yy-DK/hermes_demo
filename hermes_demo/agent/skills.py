from __future__ import annotations

from pathlib import Path

from hermes_demo.utils.helpers import ensure_dir

BUILTIN_SKILLS_DIR = Path(__file__).resolve().parent.parent.parent / "skills"


class SkillsLoader:
    def __init__(self, workspace: Path, builtin_skills_dir: Path | None = None):
        self.workspace = workspace
        self.workspace_skills = workspace / "skills"
        self.builtin_skills = builtin_skills_dir or BUILTIN_SKILLS_DIR

    def _skill_path(self, name: str) -> Path:
        workspace_path = self.workspace_skills / name / "SKILL.md"
        if workspace_path.exists():
            return workspace_path
        return self.builtin_skills / name / "SKILL.md"

    def load_skill(self, name: str) -> str | None:
        path = self._skill_path(name)
        return path.read_text(encoding="utf-8") if path.exists() else None

    def load_skills_for_context(self, names: list[str]) -> str:
        parts = []
        for name in names:
            content = self.load_skill(name)
            if content:
                parts.append(content)
        return "\n\n---\n\n".join(parts)

    def list_skills(self) -> list[str]:
        skills = []
        for base in (self.workspace_skills, self.builtin_skills):
            if not base.exists():
                continue
            for item in base.iterdir():
                if item.is_dir() and (item / "SKILL.md").exists():
                    skills.append(item.name)
        return sorted(set(skills))
