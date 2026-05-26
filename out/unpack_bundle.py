#!/usr/bin/env python3
"""
Unpack a Claude bundler standalone HTML into a fully resolved single-file HTML
with assets inlined as data: URIs.
"""
import base64
import gzip
import json
import re
import sys
from pathlib import Path

SRC = Path("/root/.claude/uploads/b3806eee-8658-4ec9-988b-eb0e8aea2574/ee5229a0-Haus_verkaufen_Norderstedt_2026__standalone_.html")
DST = Path("/home/user/akropolis/out/Haus_verkaufen_Norderstedt_2026.html")

html = SRC.read_text(encoding="utf-8")

def grab(tag_type: str) -> str | None:
    m = re.search(
        r'<script[^>]*type="' + re.escape(tag_type) + r'"[^>]*>(.*?)</script>',
        html, re.DOTALL,
    )
    return m.group(1) if m else None

manifest_raw = grab("__bundler/manifest")
template_raw = grab("__bundler/template")
extres_raw = grab("__bundler/ext_resources")

if not manifest_raw or not template_raw:
    sys.exit("missing manifest or template")

manifest = json.loads(manifest_raw)
template = json.loads(template_raw)
ext_resources = json.loads(extres_raw) if extres_raw else []

print(f"manifest entries: {len(manifest)}")
print(f"template length: {len(template)}")
print(f"ext resources: {len(ext_resources)}")

data_uris: dict[str, str] = {}
for uuid, entry in manifest.items():
    raw = base64.b64decode(entry["data"])
    if entry.get("compressed"):
        raw = gzip.decompress(raw)
    mime = entry.get("mime", "application/octet-stream")
    b64 = base64.b64encode(raw).decode("ascii")
    data_uris[uuid] = f"data:{mime};base64,{b64}"
    print(f"  {uuid[:8]}  {mime:24s}  {len(raw):>10d} bytes")

# Replace UUIDs in template with data: URIs (same logic as the JS unpacker)
for uuid, uri in data_uris.items():
    template = template.split(uuid).join if False else template.replace(uuid, uri)

# Strip integrity / crossorigin attributes — same reason as the JS unpacker:
# they cause CORS/SRI failures when sources come from data: URIs.
template = re.sub(r'\s+integrity="[^"]*"', "", template, flags=re.IGNORECASE)
template = re.sub(r'\s+crossorigin="[^"]*"', "", template, flags=re.IGNORECASE)

# Build window.__resources map (id -> uri) and inject right after <head>.
resource_map: dict[str, str] = {}
for entry in ext_resources:
    uid = entry.get("uuid")
    rid = entry.get("id")
    if uid in data_uris and rid:
        resource_map[rid] = data_uris[uid]

if resource_map:
    payload = json.dumps(resource_map).replace("</script>", "<\\/script>")
    inject = f"<script>window.__resources = {payload};</script>"
    head_open = re.search(r"<head[^>]*>", template, re.IGNORECASE)
    if head_open:
        i = head_open.end()
        template = template[:i] + inject + template[i:]

DST.parent.mkdir(parents=True, exist_ok=True)
DST.write_text(template, encoding="utf-8")
print(f"\nwrote {DST} ({DST.stat().st_size:,} bytes)")
