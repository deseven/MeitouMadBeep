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
    for m in re.finditer(r'\bName = [^,;{}"]*\? ' + lit + ' : ' + lit, src): add(m.group(1), base); add(m.group(2), base)
    for m in re.finditer(r'\b(?:Light|Medium|Heavy|Set|Springs|Screw|Thruster|Blades|Plates|Pylon)\(\s*' + lit + r',\s*' + lit, src): add(m.group(2), base)
    for m in re.finditer(r'\bSet\(\s*\w+,\s*\w+,\s*' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\bKit\(\s*\w+,\s*' + lit + r',\s*' + lit, src): add(m.group(2), base)
    for m in re.finditer(r'\bPylon\((?:[^()"]|' + lit + r')*,\s*' + lit + r'\)', src): add(m.group(m.lastindex), base)
    for m in re.finditer(r'\bGunner\(\s*' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\bGun\(\s*' + lit + r',\s*' + lit, src): add(m.group(2), base)
    for m in re.finditer(r'\b\w*(?:Bay|Side)\(\s*' + lit + r',\s*' + lit, src): add(m.group(2), base)
    for m in re.finditer(r'\b\w*Ramp\(\s*RampSide\.\w+,\s*' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\bUpgrade\(\s*EngineTier\.\w+,\s*\w+,\s*' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\byield return new\(\s*' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\bconst string OnlyOne = ' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\b(?:Gearbox|Tank|Motor|Battery|WaterTank|Bunker)\(\s*EngineTier\.\w+,\s*\w+,\s*' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\b\w+Text = ' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\bconst string \w+Name = ' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'string\[\] \w+Names\s*=\s*\[(.*?)\];', src, re.S):
        for s in re.finditer(lit, m.group(1)): add(s.group(1), base)
    for m in re.finditer(r'\w*(?:Groups|Texts) = new\(\)\s*\{(.*?)\};', src, re.S):
        for s in re.finditer(lit, m.group(1)): add(s.group(1), base)
    for m in re.finditer(r'\bnew\(\w+Id, ' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\bOwn = new\(' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\bconst string Refused = ' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'(?<!\w)\(\s*' + lit + r',\s*new Vector3\(', src): add(m.group(1), base)
    for m in re.finditer(r'\bDetail\(\s*' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\bnew BuiltInTank\(\s*' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\b(?:Changed|Noted)\(\s*' + lit, src): add(m.group(1), base)
    for m in re.finditer(r'\bDescriptions => field \?\?=\s*\[(.*?)\];', src, re.S):
        for s in re.finditer(r'\(\w+, ' + lit + r'\)', m.group(1)): add(s.group(1), base)
for t in sorted(found): print(t)
