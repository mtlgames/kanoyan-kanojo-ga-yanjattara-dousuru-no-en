"""tools/review.py reads the FIX rows codex really wrote."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import review  # noqa: E402


def test_imports_without_the_skill():
    subprocess.run([sys.executable, "-c", "import review"], cwd=TOOLS, check=True,
                   env={**os.environ, "TRANSLATE_SKILL": "nonexistent"})


@pytest.mark.parametrize("written, now, want", [
    (r'"\"Yep! A movie... right?\""', '"Yep! A movie!"', '"Yep! A movie... right?"'),
    ('""Just ignore it. Probably.""', '"Old."', '"Just ignore it. Probably."'),
    ('`"Like hell!"`', '"Old."', '"Like hell!"'),
    ('"Like hell!"', '"Old."', '"Like hell!"'),
    ('`Did you NOT read it?`', "Old?", "Did you NOT read it?"),
    ('"Bolted, full speed,"', "Old,", "Bolted, full speed,"),
    ('"Open half', '"Old half', '"Open half'),
    ('`the last half."`', 'old half."', 'the last half."'),
])
def test_fix_row(written, now, want):
    if written != '"Open half':  # not a complete row: unwrap only
        key, ticked, quoted = review.FIX.findall(f"- a - b - FIX 000a01cb: {written}\n- next finding")[0]
        assert key == "000a01cb"
        written = ticked or quoted
    assert review.unwrap(written, now) == want
