import json

p = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"
with open(p, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

def collect_all_ents(node):
    res = [node]
    hijas = node.get("HIJAS", {}).get("ENTIDAD", [])
    if isinstance(hijas, dict): hijas = [hijas]
    for h in hijas: res.extend(collect_all_ents(h))
    return res

root_ent = data["FIP"]["TRAMITE"]["ENTIDADES"]["ENTIDAD"]
all_ents = collect_all_ents(root_ent)

categories = ["GES", "GES_UA", "GES_S", "DES", "CLA", "SU", "SU_SUB", "SUR", "SUR_SUB", "RUS", "RUS_SUB"]

for cat in categories:
    matching = [e for e in all_ents if e.get("@clave", "").startswith(f"5874-821-{cat}")]
    print(f"\n=== Category 5874-821-{cat} ({len(matching)} entities) ===")
    for m in matching[:5]:
        geom = "WKT" if "GEOMETRIA" in m else "NO_GEOM"
        print(f"  {m.get('@codigo')}: {m.get('@clave')} | {m.get('@nombre')} | Geom={geom}")
