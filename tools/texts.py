# Collects MadBeep's translatable texts from its sources: python3 tools/texts.py . (from the repo root); compare with mod/locale/MadBeep.pot after adding or renaming a text
import re, sys, glob, os
root = sys.argv[1]
files = glob.glob(os.path.join(root, "src/MadBeep/**/*.cs"), recursive=True)
lit = r'"((?:[^"\\]|\\.)*)"'
found = {}
def add(t, where):
    if t: found.setdefault(t, where)
for f in sorted(files):
    src = open(f, encoding="utf-8").read()
    base = os.path.relpath(f, root)
    src = re.sub(r'///.*', '', src)
    for m in re.finditer(r'\bName = ' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\b(?:Slot|Engine|Drive|Suspension|Ride|Tyres|Screw|Blades|HogArmour)\(\s*' + lit + r',\s*' + lit, src): add(m.group(2), base)
    for m in re.finditer(r'\bGunner\(\s*' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'string\[\] \w+Names\s*=\s*\[(.*?)\];', src, re.S):
        for s in re.finditer(lit, m.group(1)): add(s.group(1), base)
    for m in re.finditer(r'\bAdd\(\w+\(\w+, ' + lit + r'\)\)', src): add(m.group(1), base)
for t in sorted(found): print(t)
