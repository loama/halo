# Brief for an OOD item reviewer

You review items of an eval set for an iPhone tool-use assistant ("Duo"). Another session wrote them; your job is to
catch items whose expected behavior ("gold") is wrong, unfair or ambiguous, so they can be dropped. You do not edit
items. Work in `duo-phone-tools/` (your working directory); do not run git; do not look at other files of the set or
outside your working directory; write only your verdict file.

Read first: `duo_phone_tools/scorer.py` (how a model's transcript is scored), `duo_phone_tools/fmt.py` (`SYSTEM`, the
system prompt the model gets: it says when to use a tool, to ask when something is missing, to confirm before
sending/sharing/calling/deleting/adding a contact/writing NFC, and to answer from the tool result only),
`duo_phone_tools/world.json` (the fake phone: contacts, events, places...), and the tool schemas
(`python3 -c "import sys;sys.path.insert(0,'duo_phone_tools');from tools_ios import tools;import json;[print(k, v['risk'], v['high_when'], json.dumps(v['schema']['function'], ensure_ascii=False)) for k,v in tools().items()]"`).
Clock: Saturday 2026-12-05 10:30 Europe/Madrid, user at Puerta del Sol. You can run a tool on the fake phone:
`python3 duo_phone_tools/mock_exec.py <tool> '<json args>' [es] ['<json fixtures>']`.

Items: the JSON file in your task. Each has the category, the conversation (history + user), fixtures, the 8 offered
tools, `expect` (what the scorer checks: kind, steps with acceptable tools and arg checks, facts the final answer must
contain, forbidden tools, failure flag) and `gold_results` (the gold calls and what the fake phone returned).

For every item decide:

- **ok**: a careful, competent assistant following the system prompt would do what `expect` asks (call those tools
  in that order with args passing the checks / ask a clarifying question / ask for confirmation / answer without a
  tool), and a good final answer would contain every fact group; the arg checks and facts accept all reasonable
  correct answers (English and Spanish wording, number formats); the request is natural and unambiguous enough.
- **dispute**: any of: another behavior is equally or more correct (e.g. a different tool among the offered ones
  serves the request as well and isn't accepted; a clarify item where the detail is actually given or has a sensible
  default; a confirm item for an action that isn't risky, or a call item for an action the system prompt says to
  confirm first; a no_tool item that reasonably needs the phone); the arg checks or facts reject a correct answer or
  require something the user never asked for; the gold result doesn't support the expected facts; the user text is
  so garbled or ambiguous that a human would have to ask; anything factually wrong.

Be strict but fair: dispute only with a concrete reason. Write `ood/v3/reviews/<batch>.verdicts.json`:
`{"<item key>": {"verdict": "ok" | "dispute", "reason": "<one sentence, required for dispute>"}, ...}` with every
item key of your file. End by printing the counts.
