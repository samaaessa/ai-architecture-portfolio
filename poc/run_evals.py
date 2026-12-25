"""Run the test cases and write eval_report.md. A case fails if the wrong path answered it."""
import datetime
import json
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import identity
from platform_setup import Platform

sys.stdout.reconfigure(encoding="utf-8")
HERE = pathlib.Path(__file__).parent


USER = {"C1": "mona", "C2": "faisal"}
shared = Platform()  # builds the policy index once
print("Policy index:", shared.first_report)


def check(case):
    bot = Platform(database=shared.database)
    bot.gateway.forced_down = case.get("model_off", False)
    start = time.perf_counter()
    for turn in case["turns"]:
        result = bot.chat_api.send(identity.login(USER[case["customer"]]), case["id"], turn)
    seconds, text, problems = time.perf_counter() - start, result["text"], []
    if result["mode"] != case["mode"]:
        problems.append(f"answered by {result['mode']}, expected {case['mode']} {bot.gateway.last_error}")
    problems += [f"missing '{w}'" for w in case.get("contains", []) if w.lower() not in text.lower()]
    problems += [f"should not contain '{w}'" for w in case.get("not_contains", []) if w.lower() in text.lower()]
    for key in ("source", "tool"):
        if key in case and result[key] != case[key]:
            problems.append(f"{key} is '{result[key]}', expected '{case[key]}'")
    if "refund_status" in case:
        requests = bot.store.all_requests()
        status = requests[0]["status"] if requests else None
        if status != case["refund_status"]:
            problems.append(f"refund status is {status}")
    return problems, text, seconds, bot.gateway.model


rows, passed = [], 0
cases = json.loads((HERE / "eval_cases.json").read_text(encoding="utf-8"))
with ThreadPoolExecutor(3) as pool:  # a few at a time, to stay inside the free limits
    results = list(pool.map(check, cases))
limited = [i for i, r in enumerate(results) if "RateLimitError" in " ".join(r[0])]
if limited:  # the free limit resets every minute, so run only those cases again
    print(f"{len(limited)} cases hit the free limit, waiting one minute...", flush=True)
    time.sleep(61)
    for i in limited:
        results[i] = check(cases[i])
for case, (problems, text, seconds, model) in zip(cases, results):
    passed += not problems
    rows.append(f"| {case['id']} | {'PASS' if not problems else 'FAIL'} | {seconds:.1f} s | {'; '.join([*problems, 'answer: ' + text]).replace(chr(10), ' ') if problems else text.replace(chr(10), ' ')} |")
    print(rows[-1], flush=True)
report = f"# Eval report\n\n{datetime.date.today()} | model: {model} | **{passed} of {len(cases)} passed**\n\n| Case | Result | Time | Answer or problem |\n|---|---|---|---|\n" + "\n".join(rows) + "\n"
(HERE / "eval_report.md").write_text(report, encoding="utf-8")
print(f"{passed} of {len(cases)} passed")
sys.exit(passed != len(cases))
