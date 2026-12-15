import json

p = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"
with open(p, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

# Collect retained entities: root + CLA-0 branch
def collect(node):
    res = {node["@codigo"]: node}
    h = node.get("HIJAS", {}).get("ENTIDAD", [])
    if isinstance(h, dict): h = [h]
    for x in h: res.update(collect(x))
    return res

root = data["FIP"]["TRAMITE"]["ENTIDADES"]["ENTIDAD"]
cla_node = [h for h in root["HIJAS"]["ENTIDAD"] if h["@codigo"] == "0000000002"][0]
retained_ents = collect(cla_node)
retained_ents[root["@codigo"]] = root
print(f"Retained entities: {len(retained_ents)}")

# Determinations without Catálogo de Protección
def collect_dets(node):
    res = {node["@codigo"]: node}
    h = node.get("HIJAS", {}).get("DETERMINACION", [])
    if isinstance(h, dict): h = [h]
    for x in h: res.update(collect_dets(x))
    return res

retained_dets = {}
retained_top_dets = []
for d in data["FIP"]["TRAMITE"]["DETERMINACIONES"]["DETERMINACION"]:
    if d.get("@codigo") != "0000000541": # exclude Catálogo de protección
        retained_top_dets.append(d)
        retained_dets.update(collect_dets(d))

print(f"Retained determinations: {len(retained_dets)}")

# Filter conditions
conds = data["FIP"]["TRAMITE"]["CONDICIONES-URBANISTICAS"]["CONDICION-URBANISTICA"]
retained_conds = []
for c in conds:
    cod = c.get("CODIGO", {})
    e_code = cod.get("ENTIDAD", {}).get("@entidad")
    d_code = cod.get("DETERMINACION", {}).get("@determinacion")
    if e_code in retained_ents and d_code in retained_dets:
        retained_conds.append(c)

print(f"Retained conditions: {len(retained_conds)}")
s_conds = len(json.dumps(retained_conds))
print(f"Retained conditions JSON size: {s_conds/(1024*1024):.2f} MB")
