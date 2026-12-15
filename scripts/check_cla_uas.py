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
hijas = root_ent.get("HIJAS", {}).get("ENTIDAD", [])
if isinstance(hijas, dict): hijas = [hijas]

cla_node = [h for h in hijas if h.get("@codigo") == "0000000002"][0]
cla_ents = collect_all_ents(cla_node)
print(f"Total entities under Clasificación branch: {len(cla_ents)}")

uas = [e for e in cla_ents if "UA" in e.get("@clave", "").upper() or "UNIDAD DE ACTUACI" in e.get("@nombre", "").upper()]
print(f"UAs under Clasificación: {len(uas)}")

# Check if there are any UAs outside Clasificación
all_ents = collect_all_ents(root_ent)
all_uas = [e for e in all_ents if "UA" in e.get("@clave", "").upper() or "UNIDAD DE ACTUACI" in e.get("@nombre", "").upper()]
print(f"Total UAs in entire FIP: {len(all_uas)}")

outside_uas = [e for e in all_uas if e not in uas]
print(f"UAs outside Clasificación: {len(outside_uas)}")
for ou in outside_uas:
    print(f" - {ou.get('@codigo')}: {ou.get('@clave')} | {ou.get('@nombre')}")
