"""Dump the full mock-phone result of every manifest example (en and es) and every smoke call (en and es), one JSON
line each, so two runs (jsc vs node, old shim vs fixed shim) can be diffed byte for byte.

    DUO_JS=node|jsc DUO_SHIM=<shim file> python parity/dump.py > out.jsonl
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "duo_phone_tools"))
import mock_exec as m  # noqa: E402

for tid in m.ios_tool_ids():
    for i, ex in enumerate(m.manifest(tid).get("examples", [])):
        fx = {k: v for k, v in (ex.get("fixtures") or {}).items() if k.startswith("@")}
        for lang in ("en", "es"):
            print(json.dumps({"kind": "example", "tool": tid, "n": i, "lang": lang, "result": m.run_tool(tid, ex.get("input", {}), lang, fx)}, ensure_ascii=False, sort_keys=True))
    for lang in ("en", "es"):
        print(json.dumps({"kind": "smoke", "tool": tid, "lang": lang, "result": m.run_tool(tid, m.SMOKE.get(tid, {}), lang)}, ensure_ascii=False, sort_keys=True))
