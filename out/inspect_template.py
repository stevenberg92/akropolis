#!/usr/bin/env python3
"""Inspect the raw bundler template (pre-asset-substitution)."""
import json, re
from pathlib import Path

SRC = Path("/root/.claude/uploads/b3806eee-8658-4ec9-988b-eb0e8aea2574/ee5229a0-Haus_verkaufen_Norderstedt_2026__standalone_.html")
html = SRC.read_text(encoding="utf-8")
m = re.search(r'<script[^>]*type="__bundler/template"[^>]*>(.*?)</script>', html, re.DOTALL)
template = json.loads(m.group(1))
Path("/home/user/akropolis/out/template_raw.html").write_text(template, encoding="utf-8")
print(f"template length: {len(template)}")
print("---- first 400 chars ----")
print(template[:400])
print("---- font-family occurrences ----")
for m in re.finditer(r"font-family:\s*['\"]?([^'\";,\)}\n]+)", template):
    print(" ", m.group(1).strip())
