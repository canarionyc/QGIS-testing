import json
from collections import Counter

p = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"
with open(p, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

# Build entity dict: code -> node
def collect_all_ents(node):
    res = {node["@codigo"]: node}
    hijas = node.get("HIJAS", {}).get("ENTIDAD", [])
    if isinstance(hijas, dict): hijas = [hijas]
    for h in hijas: res.update(collect_all_ents(h))
    return res

root_ent = data["FIP"]["TRAMITE"]["ENTIDADES"]["ENTIDAD"]
ent_map = collect_all_ents(root_ent)

# Build det dict: code -> node
def collect_all_dets(node):
    res = {node["@codigo"]: node}
    hijas = node.get("HIJAS", {}).get("DETERMINACION", [])
    if isinstance(hijas, dict): hijas = [hijas]
    for h in hijas: res.update(collect_all_dets(h))
    return res

det_map = {}
for d in data["FIP"]["TRAMITE"]["DETERMINACIONES"]["DETERMINACION"]:
    det_map.update(collect_all_dets(d))

# Find UA entities
ua_codes = {c for c, e in ent_map.items() if "UA" in e.get("@clave", "").upper() or "UNIDAD DE ACTUACI" in e.get("@nombre", "").upper()}
print(f"Total UA entities: {len(ua_codes)}")

conds = data["FIP"]["TRAMITE"]["CONDICIONES-URBANISTICAS"]["CONDICION-URBANISTICA"]
ua_conds = [c for c in conds if c.get("CODIGO", {}).get("ENTIDAD", {}).get("@entidad") in ua_codes]
print(f"Total conditions assigned to UAs: {len(ua_conds)}")

# What determinations are assigned to UAs?
ua_det_counts = Counter()
for c in ua_conds:
    d_code = c.get("CODIGO", {}).get("DETERMINACION", {}).get("@determinacion")
    d_name = det_map.get(d_code, {}).get("@nombre", "UNKNOWN")
    ua_det_counts[(d_code, d_name)] += 1

print("\nTop determinations assigned to UAs:")
for (d_code, d_name), count in ua_det_counts.most_common(20):
    print(f"  [{d_code}] {d_name}: {count} conditions")
