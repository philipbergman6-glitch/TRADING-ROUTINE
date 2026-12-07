"""The grading harness's prompts live in prompts/, not in its shell scripts,
and the grader prompt stays the text docs/RUBRIC.md section 4 freezes."""

import re
from pathlib import Path

import pytest

from scripts.grading.grade import fill_prompt

ROOT = Path(__file__).resolve().parent.parent
GRADER = ROOT / "prompts" / "grader.v1.txt"
TIEBREAK = ROOT / "prompts" / "tiebreak.v1.txt"


def rubric_grader_prompt():
    """The quoted block under section 4's "Grader prompt" heading, unwrapped to one line."""
    text = (ROOT / "docs" / "RUBRIC.md").read_text(encoding="utf-8")
    block = text.split("### Grader prompt (verbatim apart from the placeholders)\n\n", 1)[1]
    lines = []
    for line in block.splitlines():
        if not line.startswith(">"):
            break
        lines.append(line[1:].strip())
    return " ".join(lines)


def test_grader_template_is_the_rubric_section_4_prompt():
    rubric = rubric_grader_prompt()
    assert rubric.startswith("You are grading one dimension")
    template = GRADER.read_text(encoding="utf-8").split("\n\n", 1)[0]
    # The rubric's placeholders, in the harness's names. The harness passes
    # the rubric's path because a pre-rubric commit reads a copy outside the clone.
    for rubric_name, harness_name in [
        ("<path>", "{{CL}}"),
        ("<SHA>", "{{SHA}}"),
        ("docs/RUBRIC.md", "{{RUBRIC}}"),
        ("<version>", "{{VER}}"),
        ("<ID>", "{{D}}"),
    ]:
        rubric = rubric.replace(rubric_name, harness_name)
    assert template == rubric


@pytest.mark.parametrize("script", ["run_grader.sh", "run_tiebreak.sh"])
def test_scripts_read_their_prompt_from_prompts_dir(script):
    text = (ROOT / "scripts" / "grading" / script).read_text(encoding="utf-8")
    assert "You are " not in text
    assert re.search(r'grade\.py" prompt "\$PROMPTS_DIR/\w+\.v1\.txt"', text)
    assert "|| exit 2" in text


def test_fill_inserts_values_once_without_rescanning(tmp_path):
    t = tmp_path / "t.txt"
    t.write_text('at `{{SHA}}`, grader "{{GRADER}}"\n\n{{SPLITS}}\n')
    out = fill_prompt(t, ["SHA=abc=def", 'GRADER=codex "x"', "SPLITS=### X1: {{SHA}} $HOME"])
    assert out == 'at `abc=def`, grader "codex "x""\n\n### X1: {{SHA}} $HOME\n'


def test_real_templates_fill_completely():
    keys = {
        GRADER: ["CL", "SHA", "RUBRIC", "VER", "D", "RUN", "GRADER"],
        TIEBREAK: ["CL", "SHA", "RUBRIC", "VER", "D", "RUN", "CLAUDE_MODEL", "SPLITS"],
    }
    for path, names in keys.items():
        out = fill_prompt(path, [f"{n}=<{n}>" for n in names])
        assert "{{" not in out and "<SHA>" in out


@pytest.mark.parametrize(
    "pairs, message",
    [
        (["CL=x"], "needs"),  # a placeholder left empty
        (
            [f"{n}=x" for n in ("CL", "SHA", "RUBRIC", "VER", "D", "RUN", "GRADER", "EXTRA")],
            "needs",
        ),
        (["CL"], "KEY=VALUE"),
    ],
)
def test_fill_hard_fails_on_mismatched_values(pairs, message):
    with pytest.raises(SystemExit, match=message):
        fill_prompt(GRADER, pairs)


def test_fill_hard_fails_on_missing_template(tmp_path):
    with pytest.raises(SystemExit, match="unreadable"):
        fill_prompt(tmp_path / "gone.v1.txt", ["A=1"])
