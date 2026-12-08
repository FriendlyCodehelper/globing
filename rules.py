"""Game rules for Atlas (geography word chain). No Discord code in here, so it can be tested alone."""
import re, unicodedata

from data import ALIASES, CAP_ALIASES, COUNTRIES


def norm(s):
    """lowercase, no accents, only letters and numbers separated by single spaces"""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9 ]+", " ", s.lower().replace("'", ""))
    return re.sub(r"\s+", " ", s).strip()


def letters(s):
    return re.sub(r"[^a-z]", "", norm(s))


def first_letter(s):
    l = letters(s)
    return l[0] if l else ""


def last_letter(s):
    l = letters(s)
    return l[-1] if l else ""


BY_NAME = {norm(c["name"]): c for c in COUNTRIES}
BY_CAP = {norm(c["capital"]): c for c in COUNTRIES}
for a, n in ALIASES.items():
    BY_NAME.setdefault(norm(a), BY_NAME[norm(n)])
for a, n in CAP_ALIASES.items():
    BY_CAP.setdefault(norm(a), BY_NAME[norm(n)])

# every place the bot knows without asking the internet: name -> display name
BUILTIN = {}
for c in COUNTRIES:
    BUILTIN[norm(c["name"])] = c["name"]
    BUILTIN.setdefault(norm(c["capital"]), c["capital"])


def find_country(text):
    return BY_NAME.get(norm(text))


def check_capital(country, answer):
    n = norm(answer)
    c = BY_CAP.get(n)
    return bool(c and c["name"] == country["name"])


def judge(state, user, text, valid):
    """state: dict(letter, used(set of keys), last_user). Returns (ok, reason).
    valid: True/False/None (None = could not check)."""
    key = norm(text)
    if not key or not first_letter(text):
        return False, "empty"
    if state.get("letter") and first_letter(text) != state["letter"]:
        return False, "letter"
    if key in state["used"]:
        return False, "used"
    if state.get("last_user") == user:
        return False, "twice"
    if valid is None:
        return False, "unverified"
    if not valid:
        return False, "unknown"
    return True, ""


def bot_pick(letter, used, pool):
    """a place the bot answers with: starts with `letter`, not used. Prefers ones that end in a hard letter for the player."""
    opts = [v for k, v in pool.items() if k not in used and first_letter(v) == letter]
    if not opts:
        return None
    hard = "xyqzjuk"
    opts.sort(key=lambda v: (last_letter(v) not in hard, len(v)))
    return opts[0]
