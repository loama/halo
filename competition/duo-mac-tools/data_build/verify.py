"""Second opinion on a cases file: an open-weight model on Bedrock answers each case's real prompt (the one the student
sees: toolcat.render with 8 candidates), and its answer is saved next to the case id. build_rows.py keeps a training
case only when this answer agrees with the writer's gold on the decision (the same tool, or no tool for both).

    python3 data_build/verify.py --model openai.gpt-oss-120b-1:0 --cases build/raw-kimi.jsonl --out build/verify-kimi.jsonl
    python3 data_build/verify.py --model openai.gpt-oss-120b-1:0 --cases data/check-76-cases.jsonl --out build/verifier-check.jsonl

Resumes a partial output file. Spend goes to the same SPEND_FILE and CAP as gen_rows.py.
"""
import argparse
import json
import pathlib
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import gen_rows  # noqa: E402
from duo_mac_tools import toolcat as tc  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="openai.gpt-oss-120b-1:0", choices=list(gen_rows.PRICE))
    ap.add_argument("--cases", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    cases = [json.loads(l) for l in open(a.cases) if l.strip()]
    out = pathlib.Path(a.out)
    done = {json.loads(l)["id"] for l in open(out)} if out.exists() else set()
    todo = [c for c in cases if c["id"] not in done]
    lock = threading.Lock()

    def one(c):
        m = tc.render(c, tc.cands_for(c))
        try:
            text, info = gen_rows.call(a.model, m[0]["content"], m[1]["content"], "verify", max_tokens=2000, temperature=0)
        except gen_rows.OverBudget as e:
            print("STOP", e, flush=True)
            return
        except Exception as e:
            print(c["id"], "error", repr(e)[:200], flush=True)
            return
        ans = tc.parse(text)
        with lock, open(out, "a") as f:
            f.write(json.dumps({"id": c["id"], "text": text, "tool": (ans or {}).get("tool"), "parsed": ans is not None,
                                "cost": round(info["cost"], 6)}, ensure_ascii=False) + "\n")

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(one, todo))
    print(f"{len(todo)} answered, spend ${gen_rows.spent():.2f}")


if __name__ == "__main__":
    main()
