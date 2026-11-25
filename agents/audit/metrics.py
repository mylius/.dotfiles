"""Write one month's audit numbers as rows and merge them into the shared history.

Reads the per-call files the other steps wrote (claude/calls_classified.jsonl,
codex/data/units.jsonl) and corrections.md when it exists. Writes
AUDIT_OUT/metrics.csv and replaces this window's rows in
$XDG_STATE_HOME/agents-audit/metrics.csv, so a rerun doesn't duplicate them.

Columns: start, end, days, agent, section, key, count, total, rate.
rate = count / total. Sections:
- volume: call counts (no rate)
- tool: real failures per tool (Claude) or tool group (Codex), of attributable calls
- blocked: Codex sandbox/network/denied calls per tool group, of attributable calls
- cause: real failures per cause cluster, of all calls (Claude) or attributable shell calls (Codex)
- check: masked test failures (Claude), shell calls with no exit code (Codex)
- corrections: user corrections per theme, of the user messages read
"""
import collections
import csv
import datetime
import fcntl
import json
import os
import re
import sys

OUT = os.environ["AUDIT_OUT"]
START, END = os.environ["AUDIT_START"], os.environ["AUDIT_END"]
DAYS = (datetime.date.fromisoformat(END) - datetime.date.fromisoformat(START)).days + 1
STATE = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "agents-audit")
FIELDS = ["start", "end", "days", "agent", "section", "key", "count", "total", "rate"]
MIN_TOOL_CALLS = 20

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import codex_analyze  # noqa: E402  (group_of and status sets, so groups match codex/report.md)


def row(agent, section, key, count, total=None):
    rate = "" if not total else "%.5f" % (count / total)
    return {"start": START, "end": END, "days": DAYS, "agent": agent, "section": section,
            "key": key, "count": count, "total": "" if total is None else total, "rate": rate}


def claude_rows():
    path = os.path.join(OUT, "claude", "calls_classified.jsonl")
    calls, real, tags, causes = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
    tests = masked = 0
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            key = "MCP: " + r["server"] if r["server"] else r["tool"]
            calls[key] += 1
            tags[r["tag"]] += 1
            if r["category"] == "real_failure":
                real[key] += 1
                causes[r.get("cluster") or "(none)"] += 1
            if r["tool"] == "Bash" and r.get("test_like"):
                tests += 1
                masked += bool(r.get("masked_test_failure"))
    n = sum(calls.values())
    out = [row("claude", "volume", "calls", n)]
    out += [row("claude", "volume", "calls " + t, c) for t, c in sorted(tags.items())]
    out.append(row("claude", "tool", "all", sum(real.values()), n))
    out += [row("claude", "tool", k, real[k], c) for k, c in calls.most_common() if c >= MIN_TOOL_CALLS]
    out += [row("claude", "cause", k, c, n) for k, c in causes.most_common()]
    out.append(row("claude", "check", "test failure hidden by a pipe", masked, tests))
    return out


def codex_rows():
    path = os.path.join(OUT, "codex", "data", "units.jsonl")
    groups = collections.defaultdict(list)
    units = 0
    with open(path) as f:
        for line in f:
            u = json.loads(line)
            units += 1
            groups[codex_analyze.group_of(u)].append(u)
    out = [row("codex", "volume", "units", units)]
    tot_real = tot_attrib = 0
    shell_attrib, causes = 0, collections.Counter()
    for g, L in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        st = collections.Counter(u["status"] for u in L)
        if any(u["kind"] == "cell" for u in L):
            real, blk, attrib = st["js-failed"], 0, st["ok"] + st["js-failed"]
        else:
            blk = sum(st[x] for x in codex_analyze.BLOCKED)
            real = st["real"]
            attrib = st["ok"] + st["expected"] + blk + real
        tot_real += real
        tot_attrib += attrib
        if len(L) >= MIN_TOOL_CALLS:
            out.append(row("codex", "volume", g, len(L)))
            out.append(row("codex", "tool", g, real, attrib))
            if blk:
                out.append(row("codex", "blocked", g, blk, attrib))
        if L[0]["kind"] == "shell":
            shell_attrib += attrib
            causes.update(u["cluster"] or "(none)" for u in L if u["status"] == "real")
    out.insert(1, row("codex", "tool", "all (layers added)", tot_real, tot_attrib))
    out += [row("codex", "cause", k, c, shell_attrib) for k, c in causes.most_common()]
    code_shell = [u for u in groups.get("shell exec_command (code-mode inner)", [])]
    out.append(row("codex", "check", "code-mode shell, exit code not printed",
                   sum(u["unattr_reason"] == "exit-not-printed" for u in code_shell), len(code_shell)))
    out.append(row("codex", "check", "code-mode shell, unattributable",
                   sum(u["status"] == "unattr" for u in code_shell), len(code_shell)))
    return out


def corrections_rows():
    path = os.path.join(OUT, "corrections.md")
    if not os.path.exists(path):
        return []
    text = open(path).read()
    m = re.search(r"Read ([\d,]+) Claude and ([\d,]+) Codex human messages", text)
    msgs = {"claude": int(m.group(1).replace(",", "")), "codex": int(m.group(2).replace(",", ""))} if m else {}
    out, in_table = [], False
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and [c.lower() for c in cells[:3]] == ["theme", "claude", "codex"]:
            in_table = True
            continue
        if not in_table:
            continue
        if not line.startswith("|"):
            break
        if len(cells) < 3 or not cells[1].isdigit():
            continue
        for agent, cell in (("claude", cells[1]), ("codex", cells[2])):
            out.append(row(agent, "corrections", cells[0], int(cell), msgs.get(agent)))
    for agent, n in msgs.items():
        out.append(row(agent, "volume", "user messages read", n))
    return out


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def main():
    rows = claude_rows() + codex_rows() + corrections_rows()
    write(os.path.join(OUT, "metrics.csv"), rows)
    os.makedirs(STATE, exist_ok=True)
    history = os.path.join(STATE, "metrics.csv")
    with open(os.path.join(STATE, "metrics.lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        old = []
        if os.path.exists(history):
            with open(history, newline="") as f:
                old = [r for r in csv.DictReader(f) if (r["start"], r["end"]) != (START, END)]
        merged = sorted(old + rows, key=lambda r: (r["start"], r["end"]))
        write(history + ".tmp", merged)
        os.replace(history + ".tmp", history)
    print("wrote", len(rows), "rows to", history)


if __name__ == "__main__":
    main()
