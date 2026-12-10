"""The iPhone tools as the model sees them: the 96 signed packages bundled in `Apps/iOS/Resources/PhoneTools`
(branch feat/ios-tools, PR #402), turned into OpenAI-style function schemas the way the app would hand them to
MLX (`LanguageModelSession` tools -> mlx-swift-lm `applyChatTemplate(tools:)`).

The app on feat/ios-tools does not send tool schemas to any model yet: `PhoneToolRunner.offer(for:)` picks a tool
with `ToolRanker` and the chat model's system prompt says it has no tools. This file is the proposed contract:

- name: the manifest `id` (ToolManifest says it is "also the name the chat model calls it by");
- description: `summary.en`, plus one risk sentence for tools that send, share, call, delete, add a contact or
  write a tag (risk "high"), which the model must confirm in chat before calling;
- parameters: JSON Schema from `inputs` (string/number/integer/boolean, `options` -> enum, `default`,
  `required`), the same checks `ToolRuntime.validated` applies.

    TOOL_PACKAGES=... python tools_ios.py   # rewrites tools.json next to this file
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS_JSON = os.path.join(HERE, "tools.json")

# Risk: "high" = sends, shares, calls, deletes, adds a contact or writes a tag (the app adds Face ID); the model
# says what it will do and waits for a yes. "medium" = writes something the user sees (a reminder, an event, a
# notification, opens an app); the app's card asks, so a clear request is called directly. "low" = reads/computes.
HIGH = {"text_contact", "call_contact", "share_my_eta", "share_text", "nfc_tag_setup", "scan_business_card"}
# Tools whose delete/cancel argument makes one call high risk.
HIGH_WHEN = {"place_reminders": "remove", "scheduled_reminders": "cancel"}
MEDIUM_PERMS = {"calendar.write", "reminders", "ui", "shortcuts", "open.apps", "location.always", "files.write",
                "photos.add", "clipboard"}
HIGH_NOTE = (" Risk: high (it sends, shares, calls, deletes, adds a contact or writes a tag). Say exactly what you "
             "will do and get the user's yes before calling it.")
HIGH_WHEN_NOTE = " Removing or cancelling one is high risk: confirm with the user first."
TYPES = {"string": "string", "number": "number", "integer": "integer", "boolean": "boolean"}


def risk_of(m):
    if m["id"] in HIGH:
        return "high"
    reads_only = {"location", "contacts", "calendar", "system.info", "motion", "health", "local.network", "nfc",
                  "camera", "photos.pick", "files.read", "network", "model"}
    perms = set(m.get("permissions", []))
    if perms & MEDIUM_PERMS or m["id"] in ("park_here", "remind_me_at_place", "remind_me_when_leaving", "timer"):
        # A read of the clipboard alone is not a write; copying is.
        return "medium"
    return "low" if perms <= reads_only else "medium"


def schema_of(m):
    props, required = {}, []
    for f in m.get("inputs", []):
        p = {"type": TYPES[f["type"]]}
        if f.get("description"):
            p["description"] = f["description"]
        opts = [o for o in (f.get("options") or []) if o != ""]
        if opts:
            p["enum"] = opts
        if "default" in f and f["default"] not in ("", None):
            p["default"] = f["default"]
        props[f["name"]] = p
        if f.get("required"):
            required.append(f["name"])
    s = {"type": "object", "properties": props}
    if required:
        s["required"] = required
    return s


def build(ids):
    """ids: the 96 tool ids (the ones tools.json already lists); manifests come from mock_exec.package_dir."""
    from mock_exec import package_dir
    out = []
    for i in sorted(ids):
        m = json.load(open(os.path.join(package_dir(i), "manifest.json")))
        risk = risk_of(m)
        desc = m["summary"]["en"]
        if risk == "high":
            desc += HIGH_NOTE
        if i in HIGH_WHEN:
            desc += HIGH_WHEN_NOTE
        out.append({"id": i, "risk": risk, "high_when": HIGH_WHEN.get(i), "category": m["category"],
                    "permissions": m.get("permissions", []), "topics": m.get("topics", []),
                    "name_en": m["name"]["en"], "name_es": m["name"]["es"],
                    "inputs": m.get("inputs", []),
                    "schema": {"type": "function", "function": {"name": i, "description": desc,
                                                                "parameters": schema_of(m)}}})
    return out


_TOOLS = None


def tools():
    global _TOOLS
    if _TOOLS is None:
        _TOOLS = {t["id"]: t for t in json.load(open(TOOLS_JSON))}
    return _TOOLS


def schemas(ids):
    return [tools()[i]["schema"] for i in ids]


if __name__ == "__main__":
    ts = build([t["id"] for t in json.load(open(TOOLS_JSON))])
    json.dump(ts, open(TOOLS_JSON, "w"), indent=1, ensure_ascii=False)
    from collections import Counter
    print(len(ts), "tools", Counter(t["risk"] for t in ts))
