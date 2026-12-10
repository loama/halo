"""gen_traces_multi2.py with the run 4 style checks (r4filters) on every turn's score."""
import gen_traces_multi2 as M
from r4filters import style_problems

_score = M.score


def score(item, tr):
    r = _score(item, tr)
    sp = style_problems("multi_step", tr) if item.get("expect", {}).get("kind") != "confirm" else []
    if sp:
        r["pass"] = False
        r["extra"] = (r.get("extra") or []) + sp
    return r


M.score = score
if __name__ == "__main__":
    M.main()
