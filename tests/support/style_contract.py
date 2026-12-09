"""R17: what every skill text does about answers and asking. Instruction text only; no evidence of model behaviour."""

from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / "skills"


def reads_style(case, name):
    """The skill loads the language rules, then the shared style, and carries no copy of it."""
    body = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
    case.assertIn(
        "`../_shared/references/operator-language.md`, then `../_shared/references/style.md`.",
        body,
        name,
    )
    case.assertNotIn("## Working with the person", body, name)
    case.assertNotRegex(body, r"(?i)language of the person|person's language", name)
