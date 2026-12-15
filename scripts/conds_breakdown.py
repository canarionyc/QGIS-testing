import json

p = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"
with open(p, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

# Build entity dict: code -> node
def collect_all_ents(node):
    res = {node["@codigo"]: node}
    hijas = node.get("HIJAS", {}).get("ENTIDAD", [])
    if isinstance(hijas, dict): hijas = [hijas]
    for h in hijas:
        res.update(collect_all_ents(h))
    return res

root_ent = data["FIP"]["TRAMITE"]["ENTIDADES"]["ENTIDAD"]
ent_map = collect_all_ents(root_ent)

# Build det dict: code -> node
def collect_all_dets(node):
    res = {node["@codigo"]: node}
    hijas = node.get("HIJAS", {}).get("DETERMINACION", [])
    if isinstance(hijas, dict): hijas = [hijas]
    for h in hijas:
        res.update(collect_all_dets(h))
    return res

# Catalog det codes (under 0000000541)
cat_top = [d for d in data["FIP"]["TRAMITE"]["DETERMINACIONES"]["DETERMINACION"] if d.get("@codigo") == "0000000541"][0]
cat_dets = set(collect_all_dets(cat_top).keys())
print(f"Catálogo det codes: {len(cat_dets)}")

# PRO entities
pro_ents = {c for c, e in ent_map.items() if e.get("@clave", "").startswith("5874-821-PRO")}
print(f"PRO entity codes: {len(pro_ents)}")

conds = data["FIP"]["TRAMITE"]["CONDICIONES-URBANISTICAS"]["CONDICION-URBANISTICA"]
pro_conds = 0
regimen_conds = 0

for c in conds:
    cod = c.get("CODIGO", {})
    ent_code = cod.get("ENTIDAD", {}).get("@entidad")
    det_code = cod.get("DETERMINACION", {}).get("@determinacion")
    
    if ent_code in pro_ents or det_code in cat_dets:
        pro_conds += 1
    else:
        regimen_conds += 1

print(f"Total conditions: {len(conds)}")
print(f"Conditions related to Patrimonio/PRO: {pro_conds} ({pro_conds/len(conds)*100:.1f}%)")
print(f"Conditions for Regimen/UAs/Clasificacion: {regimen_conds} ({regimen_conds/len(conds)*100:.1f}%)")
