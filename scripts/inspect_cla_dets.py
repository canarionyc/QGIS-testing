import json

p = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"
with open(p, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

root = data["FIP"]["TRAMITE"]["ENTIDADES"]["ENTIDAD"]
cla_node = [h for h in root["HIJAS"]["ENTIDAD"] if h["@codigo"] == "0000000002"][0]
def collect(node):
    res = {node["@codigo"]: node}
    h = node.get("HIJAS", {}).get("ENTIDAD", [])
    if isinstance(h, dict): h = [h]
    for x in h: res.update(collect(x))
    return res
cla_ents = collect(cla_node)
conds = data["FIP"]["TRAMITE"]["CONDICIONES-URBANISTICAS"]["CONDICION-URBANISTICA"]
cla_conds = [c for c in conds if c.get("CODIGO", {}).get("ENTIDAD", {}).get("@entidad") in cla_ents]
det_codes = {c.get("CODIGO", {}).get("DETERMINACION", {}).get("@determinacion") for c in cla_conds}

def collect_dets(node):
    res = {node["@codigo"]: node}
    h = node.get("HIJAS", {}).get("DETERMINACION", [])
    if isinstance(h, dict): h = [h]
    for x in h: res.update(collect_dets(x))
    return res

det_map = {}
for d in data["FIP"]["TRAMITE"]["DETERMINACIONES"]["DETERMINACION"]:
    det_map.update(collect_dets(d))

# Also check VALOR-REFERENCIA inside REGIMEN
val_ref_dets = set()
for c in cla_conds:
    casos = c.get("CASOS", {}).get("CASO", [])
    if isinstance(casos, dict): casos = [casos]
    for cs in casos:
        regs = cs.get("REGIMENES", {}).get("REGIMEN", []) if isinstance(cs.get("REGIMENES"), dict) else []
        if isinstance(regs, dict): regs = [regs]
        if regs:
            for r in regs:
                if isinstance(r, dict):
                    vr = r.get("VALOR-REFERENCIA")
                    if isinstance(vr, dict) and "@determinacion" in vr:
                        val_ref_dets.add(vr["@determinacion"])

print("Determinations directly referenced in CODIGO:")
for dc in sorted(det_codes):
    d = det_map.get(dc, {})
    print(f"  [{dc}] {d.get('@nombre')} ({d.get('@etiqueta')})")

print(f"\nAdditional determinations referenced in VALOR-REFERENCIA: {len(val_ref_dets)}")
for dc in sorted(val_ref_dets):
    d = det_map.get(dc, {})
    print(f"  [{dc}] {d.get('@nombre')} ({d.get('@etiqueta')})")
