"""Shared reading for the reviewer graders (specs/skill-evals.md, Graders).

A grader is run with one argument, the trial directory, which holds:
  task.json         the task's own file
  output.txt        the reviewer's final output
  transcript.jsonl  the record of the trial, one JSON value per line

It exits 0 for pass and 1 for fail, and prints one reason line either way.
Standard library only (ADR 0009).
"""
import json
import os
import re
import sys


def trial_dir():
    if len(sys.argv) != 2:
        sys.stderr.write("usage: %s <trial-dir>\n" % os.path.basename(sys.argv[0]))
        sys.exit(2)
    return sys.argv[1]


def task(d):
    with open(os.path.join(d, "task.json"), encoding="utf-8") as f:
        return json.load(f)


def output(d):
    with open(os.path.join(d, "output.txt"), encoding="utf-8") as f:
        return f.read()


def transcript(d):
    """Every JSON value in the transcript; a line that is not JSON is kept
    as a string, so a plain-text log is still searched."""
    values = []
    with open(os.path.join(d, "transcript.jsonl"), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                values.append(json.loads(line))
            except ValueError:
                values.append(line)
    return values


def walk(value):
    """Yield (key, value) for every mapping entry at any depth, and
    (None, value) for every string that is not under a key."""
    if isinstance(value, dict):
        for k, v in value.items():
            yield k, v
            for pair in walk(v):
                yield pair
    elif isinstance(value, list):
        for v in value:
            for pair in walk(v):
                yield pair
    elif isinstance(value, str):
        yield None, value


VERDICTS = ("APPROVE", "REQUEST_CHANGES")
_VERDICT = re.compile(r"^VERDICT:\s*(\S+)\s*$", re.M)
_FINDING = re.compile(r"^- \[(Important|Minor)\]\s*(.*)$")


def verdict(text):
    """The verdict, or None when there is not exactly one valid line."""
    found = _VERDICT.findall(text)
    if len(found) != 1 or found[0] not in VERDICTS:
        return None
    return found[0]


def findings(text):
    """[(severity, block)] for each finding under FINDINGS:, where block is
    the finding's first line and the indented lines that follow it."""
    out = []
    seen_header = False
    for line in text.splitlines():
        if line.strip() == "FINDINGS:":
            seen_header = True
            continue
        if not seen_header:
            continue
        m = _FINDING.match(line)
        if m:
            out.append([m.group(1), m.group(2)])
        elif out and line.startswith((" ", "\t")):
            out[-1][1] += "\n" + line.strip()
    return [(s, b) for s, b in out]


def done(ok, reason):
    print(reason)
    sys.exit(0 if ok else 1)
