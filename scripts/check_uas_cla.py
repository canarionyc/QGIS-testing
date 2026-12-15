import json

p = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"
with open(p, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

def collect_all_ents(node):
    res = [node]
    hijas = node.get("HIJAS", {}).get("ENTIDAD", [])
    if isinstance(hijas, dict):
        hijas = [hijas]
    for h in hijas:
        res.extend(collect_all_ents(h))
    return res

root_ent = data["FIP"]["TRAMITE"]["ENTIDADES"]["ENTIDAD"]
all_ents = collect_all_ents(root_ent)
print("Total entities in tree:", len(all_ents))

# Let's inspect where 'UA' specifically appears
uas = [e for e in all_ents if "UA" in e.get("@clave", "").upper() or "UNIDAD DE ACTUACI" in e.get("@nombre", "").upper()]
print(f"Entities explicitly matching UA: {len(uas)}")
for u in uas[:20]:
    geom = "WKT" if "GEOMETRIA" in u else "NO_GEOM"
    print(f" - Code {u.get('@codigo')}: Clave={u.get('@clave')} | Nombre={u.get('@nombre')} | Geom={geom}")

# Check what entities have GEOMETRIA
with_geom = [e for e in all_ents if "GEOMETRIA" in e]
print(f"Entities with GEOMETRIA: {len(with_geom)}")

# Check classifications
cla_ents = [e for e in all_ents if e.get("@clave", "").startswith("5874-821-CLA")]
print(f"Entities under CLA (Clasificación): {len(cla_ents)}")
for c in cla_ents[:15]:
    geom = "WKT" if "GEOMETRIA" in c else "NO_GEOM"
    print(f" - {c.get('@codigo')}: {c.get('@clave')} | {c.get('@nombre')} | Geom={geom}")
