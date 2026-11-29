import collections
import re
import sys


def main(path):
    with open(path, encoding="utf-8-sig") as f:
        lines = [line.rstrip("\n") for line in f if line.strip()]
    print("LINES:", len(lines))
    labels = collections.Counter()
    for line in lines:
        m = re.match(r"\s*\(:([^\s{(]+)", line)
        if m:
            labels[m.group(1)] += 1
    print("LABELS:", labels.most_common())
    print("--- first 12 ---")
    for line in lines[:12]:
        print(line)
    print("--- longest ---")
    print(max(lines, key=len)[:1200])


if __name__ == "__main__":
    main(sys.argv[1])