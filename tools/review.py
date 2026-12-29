"""Text reviews by the review agent of docs/decisions.md (D8: codex), several at a time.

    python -X utf8 tools/review.py batch NAME=b017,b018 ...   pairs of those batches -> work/review/NAME.md
    python -X utf8 tools/review.py story CHAPTER ...          work/qa/story/chapters/CHAPTER.txt -> work/review/story_CHAPTER.md
    python -X utf8 tools/review.py fixes REPORT.md ...        the FIX rows of reports as id<TAB>English, for batches.py fix

The agent can't open files, so the brief, glossary, style reference, synopsis and text all go into its prompt."""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/review"
AGENT = "codex"
FIX = re.compile(r'FIX\s+`?([0-9a-z_]+)`?\s*:\s*(?:`([^`\n]+)`|"(.*?)"(?=\s*(?:[;,.]\s|[;,.]?$|FIX\b)))', re.M)


def review(job):
    from skill import SKILL  # only the reviewer run needs the skill; the FIX parser's test must not

    name, brief, text = job
    prompt = "\n\n".join([*(f"<file name={p}>\n{(ROOT / p).read_text(encoding='utf-8')}\n</file>" for p in
                            (brief, "glossary.md", "docs/style-reference.md", "docs/synopsis.md")),
                          f"<text>\n{text.read_text(encoding='utf-8')}\n</text>", "Return the report only."])
    out = OUT / f"{name}.md"
    p = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), AGENT, "--out", str(out)],
                       input=prompt, text=True, encoding="utf-8", errors="replace", capture_output=True, cwd=ROOT)
    report = out.read_text(encoding="utf-8") if p.returncode == 0 else (p.stdout + p.stderr)[-600:]
    counts = {k: len(re.findall(r"^\s*[-*] ", part, re.M)) for k, part in
              re.findall(r"#### (Critical|Important|Minor)(.*?)(?=\n###|\Z)", report, re.S)}
    return p.returncode, f"{name}: {counts or report} | {report.rsplit('### Assessment', 1)[-1].strip()[:200]}"


def fixes(names):
    """Rows for batches.py fix. Reviewers wrap a row in quotes, backticks or both, so a dialogue row gets back the
    opening and closing quote its current English has."""
    entries, rows = batches.index(), {}
    for name in names:
        report = Path(name).read_text(encoding="utf-8")
        found = FIX.findall(report)
        if len(found) != len(re.findall(r"FIX\s+`?[0-9a-z_]+`?\s*:", report)):
            print(f"{name}: some FIX rows not read, check by hand", file=sys.stderr)
        rows.update((key, unwrap(ticked or quoted, entries[key]["en"].strip())) for key, ticked, quoted in found)
    for key, text in rows.items():
        print(key, text, sep="\t")


def unwrap(text, now):
    text = text.replace('\\"', '"').strip()
    if text[:1] == text[-1:] == '"' and len(text) > 1:
        text = text[1:-1]  # the wrapper; with it gone, any quote still there is the row's own
    return ('"' * (now[:1] == '"' != text[:1])) + text + ('"' * (now[-1:] == '"' != text[-1:]))


def main(argv):
    mode, names = argv[0], argv[1:]
    if mode == "fixes":
        return fixes(names)
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = []
    for name in names:
        if mode == "batch":
            name, _, parts = name.partition("=")
            batches.pairs(parts.split(","), OUT / f"{name}.txt")
            jobs.append((name, "docs/reviewer-brief.md", OUT / f"{name}.txt"))
        else:
            jobs.append((f"story_{name}", "docs/story-reviewer-brief.md", ROOT / f"work/qa/story/chapters/{name}.txt"))
    failed = 0
    jobs.sort(key=lambda job: -job[2].stat().st_size)  # longest first, so none is left running alone at the end
    with ThreadPoolExecutor(4) as pool:
        for code, line in pool.map(review, jobs):
            print(line, flush=True)
            failed |= code
    return failed


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
