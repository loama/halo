"""Freeze the OOD eval set (EVAL ONLY: never put these items in a training file).

Every batch item goes through the checks, in order; the first failing check drops it:
  gold      gold or history calls fail on the mock phone (build_eval's check)
  oracle    the oracle policy (gold calls, echo of the tool text) fails the item: unpassable
  overlap   overlap2 hit against train-run2, tool_eval and fresh seeds 1-4 (any user turn)
  dup       near-duplicate of an earlier OOD item (same overlap2 rule within the set)
  template  a gen_fresh family produces it (same signature and masked text ratio >= 0.75)
  review    the second Claude session disputed it
Then the kept items are cut to the per-category targets (the main eval's mix scaled to 150), alternating en/es in the
mixed categories, and written to data/ood-v1.jsonl with ids ood-<cat>-NNN. ood/freeze.json records the counts,
the template-distance figures, the tools used and the file's sha256.

    python3 ood/build_ood.py [--set v1|v2|v3] [--no-review]

--set v2 (OOD2): batches and reviews in ood/v2/, output data/ood-v2.jsonl with ids ood2-<cat>-NNN, ood/v2/freeze.json,
and the overlap check also runs against every user turn of data/ood-v1.jsonl.
--set v3 (OOD3): ood/v3/, data/ood-v3.jsonl, ids ood3-<cat>-NNN, ood/v3/freeze.json; overlap against train-run3
(instead of train-run2), tool_eval, fresh seeds 1-4, ood-v1 and ood-v2.
"""
import collections
import difflib
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ood_lib as L  # noqa: E402
from loop import run_item  # noqa: E402
from oracle import oracle  # noqa: E402
from scorer import score  # noqa: E402
from tools_ios import tools  # noqa: E402

SET = sys.argv[sys.argv.index("--set") + 1] if "--set" in sys.argv else "v1"
if SET == "v1":
    OUT, SETDIR, PREFIX = os.path.join(L.ROOT, "data", "ood-v1.jsonl"), L.HERE, "ood"
elif SET == "v2":
    OUT, SETDIR, PREFIX = os.path.join(L.ROOT, "data", "ood-v2.jsonl"), os.path.join(L.HERE, "v2"), "ood2"
    L.use_ood1()
elif SET == "v3":
    OUT, SETDIR, PREFIX = os.path.join(L.ROOT, "data", "ood-v3.jsonl"), os.path.join(L.HERE, "v3"), "ood3"
    L.use_v3()
else:
    raise SystemExit(f"unknown set {SET}")
FREEZE = os.path.join(SETDIR, "freeze.json")
TARGET = {"single_en": 30, "single_es": 24, "multi_step": 20, "clarify": 15, "no_tool": 24, "risky": 20, "errors": 17}
NOTE = "EVAL ONLY: out-of-distribution eval item, never use it (or anything derived from it) in a training file."
NEVER_USED = ["regex_test", "clipboard_place_eta", "clipboard_to_reminder", "photo_qr_read", "read_aloud", "boarding_pass_scan",
              "start_place_tracking", "json_format", "receipt_to_expense", "travel_day_pack", "birthday_reminders", "speed_now",
              "wifi_qr_password", "contrast_check", "markdown_table", "scan_event_to_calendar", "uuid_generator",
              "photo_text_extract", "copy_my_address", "system_overview", "activity_breakdown", "loan_calculator", "qr_scan",
              "scan_to_reminders", "smart_home_hubs", "visit_timeline", "trip_local_time", "scan_to_text", "base64_codec",
              "color_convert", "meet_halfway", "charge_before_you_go", "network_check_iphone", "case_convert", "weekly_activity"]


def item_tools(row):
    e = row["expect"]
    out = [t for s in e.get("steps", []) for t in s["tool"][:1]]
    out += [f if isinstance(f, str) else f["tool"] for f in e.get("forbid") or []]
    out += [c["name"] for m in row["history"] for c in (m.get("tool_calls") or [])]
    return list(dict.fromkeys(out))


def near(a, b):
    fa, fb = L.fold(a), L.fold(b)
    if fa == fb:
        return True
    if min(len(fa.split()), len(fb.split())) <= 3:
        return False
    ga, gb = L.grams(fa), L.grams(fb)
    return len(ga & gb) / len(ga | gb) >= 0.5 or difflib.SequenceMatcher(None, fa, fb).ratio() >= 0.85


def main():
    use_review = "--no-review" not in sys.argv
    batches = sorted(f for f in os.listdir(os.path.join(SETDIR, "batches")) if f.endswith(".py"))
    dropped = collections.defaultdict(list)
    kept, tpl_all = [], []
    ov_src = collections.Counter()  # candidates with an overlap hit, per corpus source (any user turn)
    for b in batches:
        name = b[:-3]
        verdicts = {}
        vp = os.path.join(SETDIR, "reviews", f"{name}.verdicts.json")
        if use_review:
            if not os.path.exists(vp):
                raise SystemExit(f"no review for {name}: run ood/run_reviewer.sh {name} (or --no-review for a dry run)")
            verdicts = json.load(open(vp))
        for k, (spec, meta) in enumerate(L.load_batch(os.path.join(SETDIR, "batches", b))):
            key = f"{name}#{k + 1}"
            row, bad = L.build(spec, key)
            tc = L.template_check(row)
            tpl_all.append(tc)
            why = None
            if bad:
                why = ("gold", bad[0])
            else:
                sc = score(row, run_item(row, oracle(row))[0])
                if not sc["pass"]:
                    why = ("oracle", {k2: sc[k2] for k2 in ("tool", "args", "behave", "ground", "missing_facts")})
            ov = L.item_overlaps(row)
            for srcname in {x for o in ov for x in o[5]}:
                ov_src[srcname] += 1
            if not why:
                if ov:
                    why = ("overlap", ov[0][:4] + (ov[0][5],))
            if not why:
                for other in kept:
                    if any(near(a, c) for a in L.user_turns(row) for c in L.user_turns(other[0])):
                        why = ("dup", other[0]["user"][:80])
                        break
            if not why and tc["hit"]:
                why = ("template", tc)
            if not why and use_review:
                v = verdicts.get(key)
                if v is None:
                    why = ("review", "missing verdict")
                elif v.get("verdict") != "ok":
                    why = ("review", v.get("reason"))
            if why:
                dropped[why[0]].append({"key": key, "user": row["user"][:100], "why": why[1]})
                continue
            row["ood"] = dict(meta, source_key=key, template=tc)
            kept.append((row, meta))
    # cut to the targets: first come first, alternating languages in the mixed categories
    final = []
    for cat, n in TARGET.items():
        pool = [r for r, _ in kept if r["cat"] == cat]
        if cat in ("single_en", "single_es"):
            pick = pool[:n]
        else:
            by = {lg: [r for r in pool if r["lang"] == lg] for lg in ("es", "en")}
            pick, i = [], 0
            while len(pick) < n and (by["es"] or by["en"]):
                lg = ("es", "en")[i % 2]
                if by[lg]:
                    pick.append(by[lg].pop(0))
                i += 1
        if len(pick) < n:
            print(f"WARNING: {cat}: only {len(pick)} of {n}")
        for r in pool:
            if r not in pick:
                dropped["surplus"].append({"key": r["ood"]["source_key"], "user": r["user"][:100]})
        for j, r in enumerate(pick):
            r["id"] = f"{PREFIX}-{cat}-{j + 1:03d}"
            r["eval_only"] = NOTE
            final.append(r)
    with open(OUT, "w") as f:
        for r in final:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    sha = hashlib.sha256(open(OUT, "rb").read()).hexdigest()
    used = collections.Counter(t for r in final for t in item_tools(r))
    T = tools()
    summary = {
        "note": NOTE, "file": os.path.relpath(OUT, L.ROOT), "sha256": sha, "n": len(final),
        "by_cat": dict(collections.Counter(r["cat"] for r in final)),
        "by_lang": dict(collections.Counter(r["lang"] for r in final)),
        "by_variant": dict(collections.Counter(r["ood"]["variant"] for r in final)),
        "styles": dict(collections.Counter(s for r in final for s in r["ood"]["style"])),
        "writers": dict(collections.Counter(f"{r['ood']['writer']} {r['ood']['written']}" for r in final)),
        "candidates": sum(len(L.load_batch(os.path.join(SETDIR, "batches", b))) for b in batches),
        "dropped_counts": {k: len(v) for k, v in dropped.items()},
        "checks": {"gold_fail": len(dropped["gold"]), "oracle_fail": len(dropped["oracle"]),
                   "overlap_drop": len(dropped["overlap"]), "dup_drop": len(dropped["dup"]),
                   "template_drop": len(dropped["template"]), "review_drop": len(dropped["review"]),
                   "candidates_with_overlap_hit_by_source": {k: ov_src[k] for k in L.CORPUS}},
        "template_distance": {
            "final_items_a_family_would_produce": sum(r["ood"]["template"]["hit"] for r in final),
            "final_items_same_signature_as_a_family": sum(r["ood"]["template"]["sig"] for r in final),
            "final_mean_best_masked_text_ratio_vs_any_family": round(sum(r["ood"]["template"]["any_text"] for r in final) / max(1, len(final)), 3),
            "candidates_hit": sum(t["hit"] for t in tpl_all), "candidates": len(tpl_all)},
        "tools_used": dict(sorted(used.items(), key=lambda x: -x[1])),
        "never_used_tools_covered": sorted(t for t in NEVER_USED if used[t]),
        "never_used_tools_missing": sorted(t for t in NEVER_USED if not used[t]),
        "items_with_a_never_used_tool": sum(any(t in NEVER_USED for t in item_tools(r)) for r in final),
        "dropped": dropped,
    }
    assert set(used) <= set(T)
    json.dump(summary, open(FREEZE, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k not in ("dropped", "tools_used")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
