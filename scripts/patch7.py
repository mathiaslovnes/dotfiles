#!/usr/bin/env python3
"""Contrast prompts: a line break in the sentence stays a line break instead of gluing
the two sentences together."""
import os, sys
os.chdir(os.path.expanduser(sys.argv[1]))
p = "alx/contrast.py"
s = open(p, encoding="utf-8").read()
a = '''    sentence = re.sub(r"<[^>]+>", "", note[sf]) if sf in note else ""'''
b = '''    sentence = re.sub(r"<[^>]+>", "", re.sub(r"(?i)<br\\s*/?>", "\\n", note[sf])) if sf in note else ""'''
assert s.count(a) == 1, s.count(a)
open(p, "w", encoding="utf-8").write(s.replace(a, b))
print("patched")
