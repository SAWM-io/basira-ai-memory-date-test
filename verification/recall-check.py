"""Read-only check: for every "days between" and "counting" question, are the facts needed to answer
(and, for dates, the right day) inside the memories Basira's recall returns?

Replays POST /recall (depth "adaptive", the same call the adapter makes) on the run's synthetic entities.
It writes nothing to memory. Needs BASIRA_API_KEY and BASIRA_SPACE_ID in the environment.

  python3 extract... (see README) then: python3 -I recall-check.py
"""
import json, os, pathlib, urllib.request, uuid

BASE = "https://basira-api.sawm.io/api/v1/basira"
SPACE, KEY = os.environ["BASIRA_SPACE_ID"], os.environ["BASIRA_API_KEY"]
HERE = pathlib.Path(__file__).resolve().parent


def call(method, path, body=None):
    req = urllib.request.Request(BASE + "/spaces/" + SPACE + path, method=method,
                                 data=None if body is None else json.dumps(body).encode())
    req.add_header("Authorization", "Bearer " + KEY)
    if body is not None:
        req.add_header("Content-Type", "application/json")
        req.add_header("Idempotency-Key", "verify-recall-" + uuid.uuid4().hex)
    with urllib.request.urlopen(req, timeout=120) as res:
        return json.loads(res.read())


# The run's entities are named "ai-memory-date-test 28/11 <customer> full".
entities, after = {}, None
while True:
    page = call("GET", "/entities?limit=200" + ("&after=" + after if after else ""))
    for e in page.get("entities", []):
        name = (e.get("name") or "").split()
        if name[:2] == ["ai-memory-date-test", "28/11"] and name[-1] == "full":
            entities.setdefault(name[2], e["entity_id"])
    nxt = page.get("next_cursor")
    if not nxt or nxt == after or len(entities) >= 15:
        break
    after = nxt

answers = {}
for line in open(HERE.parent / "answers" / "answers-basira-full.jsonl"):
    row = json.loads(line)
    if "qid" in row:
        answers.setdefault(row["qid"], []).append(row["answer"])

out = []
for line in open(HERE / "questions-days-and-counting.jsonl"):
    q = json.loads(line)
    evidence = call("POST", "/recall", {"query": q["q"], "entity_id": entities[q["id"][0]], "depth": "adaptive"}).get("evidence", [])
    facts = []
    for need in q["ev"]:
        hits = [p for p in evidence if need["marker"] in (p.get("excerpt") or "").lower()]
        dates = sorted({(p.get("event_time") or "")[:10] for p in hits})
        facts.append({"marker": need["marker"], "expected_date": need.get("date"), "returned_dates": dates,
                      "ok": bool(hits) and ("date" not in need or need["date"] in dates)})
    out.append({"id": q["id"], "type": q["type"], "expected": q["n"], "model_answers": answers.get(q["id"]),
                "memories_returned": len(evidence), "all_needed_facts_returned": all(f["ok"] for f in facts), "facts": facts})
    print(q["id"], q["type"], "needed facts returned:", out[-1]["all_needed_facts_returned"])
(HERE / "recall-check.json").write_text(json.dumps(out, indent=1))
print("TOTAL", sum(r["all_needed_facts_returned"] for r in out), "/", len(out))
