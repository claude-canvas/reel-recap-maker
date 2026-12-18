#!/usr/bin/env python
"""run_jobs.py jobs.json [parallel=8] -> renders up to N pending shots in parallel, each killed at 24 s.
A shot counts as done (<out>.ok) only when it has exactly the planned frame count.
Call again until it prints 'pending 0'. Delete a shot's .ok to re-render it."""
import json, os, subprocess, sys
J = json.load(open(sys.argv[1])); P = int(sys.argv[2]) if len(sys.argv) > 2 else 8
pend = [j for j in J if not os.path.exists(j[0] + ".ok")]
print("pending", len(pend))
procs = [(o, n, subprocess.Popen(["timeout", "-s", "KILL", "24", "bash", "-c", c], stderr=subprocess.PIPE, text=True)) for o, n, c in pend[:P]]
for o, n, p in procs:
    err = p.communicate()[1]
    got = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=nb_read_packets", "-of", "csv=p=0", o], capture_output=True, text=True).stdout.strip() if os.path.exists(o) else "0"
    ok = p.returncode == 0 and got == str(n)
    if ok: open(o + ".ok", "w").close()
    print(os.path.basename(o), "OK" if ok else f"FAIL rc={p.returncode} frames={got}/{n} {err[-300:]}")
