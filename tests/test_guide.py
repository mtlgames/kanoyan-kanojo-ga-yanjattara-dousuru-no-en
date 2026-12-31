"""The player's guide (docs/guide) quotes the game: **bold** = words on the screen, so each must be in the script or a redrawn picture."""
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = sorted((ROOT / 'docs' / 'guide').rglob('*.md'))
ART = {  # English in the original game's own pictures, so in no file of ours
    'STORY MODE', 'PUZZLE MODE', 'TUTORIAL', 'OPTION', 'START', 'LOAD', 'SAVE', 'DELETE', 'TITLE', 'LOG', 'AUTO', 'SKIP', 'STOP',
    'MENU', 'QUICKSAVE', 'QUICKLOAD', 'Message Speed', 'Message Skip', 'Auto Speed', 'BGM Volume', 'SE Volume', 'TURN',
    'BEST TURN', 'CLEAR TURN', 'YOUR CLEAR TURN', 'BEST CLEAR TURN', 'CLEAR!', 'CLEAR!!', 'FAILED!', 'GAME OVER', 'EXIT', 'YES', 'NO',
}
STAGE = re.compile(r'(level \d|story \d|natsumi|akiguchi|chiwa) ?- ?\d+|level \d')  # drawn from the stage-name picture


def norm(s):
    s = re.sub(r'</?fs[^>]*>', '', s.replace('\\n', ' ').replace('\n', ' '))
    return ' '.join(s.split()).strip('".').lower()


def game_text():
    text = [row['en'] for f in (ROOT / 'script').glob('*.json') for row in json.loads(f.read_text(encoding='utf-8'))]
    tree = ast.parse((ROOT / 'tools' / 'gfx.py').read_text(encoding='utf-8'))
    text += [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    return {norm(t) for t in (*text, *ART)}


def test_names_are_current():
    have = game_text()
    bad = [f'{p.name}: {b}' for p in PAGES for b in re.findall(r'\*\*(.+?)\*\*', p.read_text(encoding='utf-8'), re.S)
           if norm(b) not in have and not STAGE.fullmatch(norm(b))]
    assert PAGES and not bad, bad


def test_routes_have_the_stated_length():
    """Every folded answer says how many turns it takes; the moves must add up to that."""
    seen = 0
    for p in (ROOT / 'docs' / 'guide').rglob('*.md'):
        for turns, moves in re.findall(r'^Turns: (\d+)\n\n```text\n(.+?)\n```$', p.read_text(encoding='utf-8'), re.S | re.M):
            steps = re.findall(r'(right|left|up|down|wait)(?: x(\d+))?', moves)
            assert ', '.join(f'{m} x{n}' if n else m for m, n in steps) == ' '.join(moves.split()), f'{p.name}: {moves}'
            assert sum(int(n or 1) for _, n in steps) == int(turns), f'{p.name}: {moves}'
            seen += 1
    assert seen == 31  # ten per route, and the last stage of Puzzle Mode


def test_links():
    slug = lambda h: re.sub(r'[^\w\- ]', '', h.lower()).strip().replace(' ', '-')
    bad = []
    for p in PAGES:
        for link in re.findall(r'\]\(([^)]+)\)', p.read_text(encoding='utf-8')):
            if '://' in link:
                continue
            path, _, anchor = link.partition('#')
            f = (p.parent / path).resolve() if path else p
            if not f.is_file() or anchor and anchor not in {slug(h) for h in re.findall(r'^#+ (.+)$', f.read_text(encoding='utf-8'), re.M)}:
                bad.append(f'{p.name}: {link}')
    assert not bad, bad


def test_pictures():
    """Every picture link has alt text and points at a file, spelled as GitHub needs it (Windows ignores case); no file is left unused."""
    img = ROOT / 'docs' / 'guide' / 'img'
    used = set()
    for p in PAGES:
        for alt, link in re.findall(r'!\[([^\]]*)\]\(([^)]+)\)', p.read_text(encoding='utf-8')):
            assert alt and (p.parent / link).parent.resolve() == img.resolve(), f'{p.name}: {link}'
            used.add(link.rpartition('/')[2])  # not resolve().name, which corrects the case
    assert used and used == {f.name for f in img.iterdir()}
