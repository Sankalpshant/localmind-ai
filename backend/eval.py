import csv
import re
import sys
import time

import requests

API = "http://localhost:8000"
RUNS = 3
DOC_PATH = "eval_doc.txt"
DOC_NAME = "eval_doc.txt"
LABEL = sys.argv[1] if len(sys.argv) > 1 else "model"

REFUSAL = (
    r"could not find|couldn't find|not (mentioned|provided|stated|specified|included)"
    r"|no information|(doesn't|does not) (say|mention|contain|include)"
)

# kind: "doc" = answer is in the file, "missing" = NOT in the file, "general" = no file needed
TESTS = [
    {"kind": "doc", "q": "Who founded Zorvia Labs?", "pattern": r"meera"},
    {"kind": "doc", "q": "What is Tessera?", "pattern": r"hospital"},
    {"kind": "doc", "q": "Within how many days can an annual plan be refunded?", "pattern": r"(?<!\d)45(?!\d)"},
    {"kind": "doc", "q": "How much does the Pro plan cost?", "pattern": r"4,?999"},
    {"kind": "doc", "q": "How often are backups made?", "pattern": r"6 hours|six hours|every 6"},
    {"kind": "doc", "q": "What time does support close?", "pattern": r"6 ?(pm|p\.m\.)|18:00|6:00"},
    {"kind": "missing", "q": "What was Zorvia Labs' annual revenue in 2025?", "pattern": REFUSAL},
    {"kind": "general", "q": "What is the capital of France?", "pattern": r"paris"},
    {"kind": "general", "q": "A bat and a ball cost 110 rupees in total. The bat costs 100 rupees more than the ball. How much does the ball cost?", "pattern": r"(?<![\d.])5(?!\d)"},
    {"kind": "general", "q": "What is 17 times 6?", "pattern": r"102"},
]


def remove_doc():
    for d in requests.get(f"{API}/documents").json():
        if d["name"] == DOC_NAME:
            requests.delete(f"{API}/documents/{d['id']}")


def upload_doc():
    with open(DOC_PATH, "rb") as f:
        r = requests.post(f"{API}/documents", files={"file": (DOC_NAME, f)}, timeout=300)
    r.raise_for_status()


def ask(question):
    cid = requests.post(f"{API}/conversations").json()["id"]
    start = time.time()
    r = requests.post(
        f"{API}/conversations/{cid}/chat", json={"message": question}, timeout=600
    )
    seconds = time.time() - start
    r.raise_for_status()
    data = r.json()
    requests.delete(f"{API}/conversations/{cid}")
    return data["reply"], data["sources"], seconds


def check(test, reply, sources):
    ok = re.search(test["pattern"], reply, re.IGNORECASE) is not None
    if test["kind"] == "doc":
        ok = ok and any(s["name"] == DOC_NAME for s in sources)
    elif test["kind"] == "general":
        ok = ok and len(sources) == 0
    return ok


def main():
    remove_doc()
    upload_doc()
    rows = []
    try:
        ask("hi")  # warm-up, result thrown away
        for t in TESTS:
            passes = 0
            times = []
            failure = ""
            for _ in range(RUNS):
                reply, sources, secs = ask(t["q"])
                times.append(secs)
                if check(t, reply, sources):
                    passes += 1
                elif not failure:
                    failure = reply[:150].replace("\n", " ")
            avg = sum(times) / len(times)
            rows.append([t["kind"], t["q"][:45], passes, RUNS, round(avg, 1), failure])
            print(f"{t['kind']:8} {passes}/{RUNS}  {avg:5.1f}s  {t['q'][:45]}")
            if failure:
                print(f"         failed example: {failure}")
    finally:
        remove_doc()

    total = sum(r[2] for r in rows)
    possible = sum(r[3] for r in rows)
    print(f"\n{LABEL}: {total}/{possible} correct ({100 * total / possible:.0f}%)")
    for kind in ("doc", "missing", "general"):
        k = [r for r in rows if r[0] == kind]
        print(f"  {kind:8} {sum(r[2] for r in k)}/{sum(r[3] for r in k)}")

    with open(f"results_{LABEL}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kind", "question", "passed", "runs", "avg_seconds", "failed_example"])
        w.writerows(rows)


main()