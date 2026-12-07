#!/usr/bin/env python3
"""Print e2e.py's results on master and on the fix side by side, one row per
case: checks passed out of checks run, per editor.

    matrix.py BEFORE.json AFTER.json"""
import json, sys

runs = [json.load(open(p)) for p in sys.argv[1:3]]
eds = ["nvim", "vim.basic"]
cases = []
for r in runs:
    for x in r["results"]:
        if x["case"] not in cases:
            cases.append(x["case"])


def cell(r, case, ed):
    xs = [x for x in r["results"] if x["case"] == case and x["editor"] == ed]
    if not xs:
        return "not run"
    ok = sum(x["ok"] for x in xs)
    return "%d/%d %s" % (ok, len(xs), "ok" if ok == len(xs) else "FAIL")


print("%-15s %-24s %-24s" % ("", "master %s" % runs[0]["rev"], "fix %s" % runs[1]["rev"]))
print("%-15s %-11s %-12s %-11s %-12s" % ("case", "Neovim", "Vim", "Neovim", "Vim"))
for c in cases:
    print("%-15s %-11s %-12s %-11s %-12s" % (c, cell(runs[0], c, eds[0]), cell(runs[0], c, eds[1]),
                                              cell(runs[1], c, eds[0]), cell(runs[1], c, eds[1])))
tot = [(sum(x["ok"] for x in r["results"]), len(r["results"])) for r in runs]
print("%-15s %-24s %-24s" % ("all", "%d of %d pass" % tot[0], "%d of %d pass" % tot[1]))
