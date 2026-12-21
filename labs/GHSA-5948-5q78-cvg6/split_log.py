"""Split a pretalx server log into benign / exploit parts using the ?lab-phase= marker requests."""
import sys

src, benign_out, exploit_out = sys.argv[1:4]
phase, parts = None, {"benign": [], "exploit": []}
for line in open(src, encoding="utf-8", errors="replace"):
    if "lab-phase=benign-start" in line:
        phase = "benign"
    elif "lab-phase=exploit-start" in line:
        phase = "exploit"
    elif "lab-phase=end" in line:
        phase = None
    elif phase and '" ' in line and "HTTP/" in line:
        parts[phase].append(line)
open(benign_out, "w").writelines(parts["benign"])
open(exploit_out, "w").writelines(parts["exploit"])
print(f"{src}: benign {len(parts['benign'])} lines, exploit {len(parts['exploit'])} lines")
