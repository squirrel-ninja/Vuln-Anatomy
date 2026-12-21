"""Turn `strace -f -e trace=execve,clone,clone3,fork,vfork` output into Sigma process_creation events.

Usage: python -m pipeline.strace2events trace.log > events.jsonl
Each event: {"Image", "ParentImage", "CommandLine", "CurrentDirectory"?}. Lab-only helper.
"""
import json
import re
import sys

EXEC = re.compile(r'^(\d+)\s+execve\("([^"]+)", \[(.*?)\]')
SPAWN = re.compile(r'^(\d+)\s+(?:clone3?|v?fork)\(.*\)\s+=\s+(\d+)')
RESUMED = re.compile(r'^(\d+)\s+<\.\.\. (?:clone3?|v?fork) resumed>.*=\s+(\d+)')
EXEC_DONE = re.compile(r'^(\d+)\s+<\.\.\. execve resumed>.*=\s+0')


def main(path: str) -> None:
    parent, image, pending = {}, {}, {}

    def emit(pid, img, argv):
        args = re.findall(r'"((?:[^"\\]|\\.)*)"', argv)
        print(json.dumps({"Image": img, "ParentImage": image.get(parent.get(pid)) or "",
                          "CommandLine": " ".join(args)}))
        image[pid] = img

    for line in open(path):
        m = EXEC_DONE.match(line)
        if m and m.group(1) in pending:
            emit(m.group(1), *pending.pop(m.group(1)))
            continue
        m = SPAWN.match(line) or RESUMED.match(line)
        if m:
            parent[m.group(2)] = m.group(1)
            image.setdefault(m.group(2), image.get(m.group(1)))
            continue
        m = EXEC.match(line)
        if m:
            pid, img, argv = m.groups()
            if "<unfinished" in line:
                pending[pid] = (img, argv)
            elif re.search(r"\)\s+=\s+0", line):
                emit(pid, img, argv)


if __name__ == "__main__":
    main(sys.argv[1])
