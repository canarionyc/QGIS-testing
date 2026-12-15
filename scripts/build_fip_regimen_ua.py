import json
import os
import time

t0 = time.time()

src_path = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"
dst_path = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip_regimen_ua.json"

print(f"Loading source JSON: {src_path}...")
with open(src_path, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

fip = data["FIP"]
tramite = fip["TRAMITE"]

# 1. Filter ENTIDADES
print("Filtering ENTIDADES...")
root_ent = tramite["ENTIDADES"]["ENTIDAD"]
hijas_ent = root_ent.get("HIJAS", {}).get("ENTIDAD", [])
if isinstance(hijas_ent, dict):
    hijas_ent = [hijas_ent]

# We want branch 0000000002: Clasificación (which holds all CLA, SU, SUR, RUS, GES, GES_UA, GES_S, DES)
cla_node = [h for h in hijas_ent if h.get("@codigo") == "0000000002"][0]

# Construct filtered ENTIDADES tree
filtered_root_ent = {
    "@codigo": root_ent.get("@codigo"),
    "@nombre": root_ent.get("@nombre"),
    "@clave": root_ent.get("@clave"),
    "HIJAS": {
        "ENTIDAD": [cla_node]
    }
}
if "GEOMETRIA" in root_ent:
    filtered_root_ent["GEOMETRIA"] = root_ent["GEOMETRIA"]

filtered_entidades = {
    "ENTIDAD": filtered_root_ent
}

# Collect all retained entity codes
def collect_ent_codes(node):
    res = {node["@codigo"]}
    h = node.get("HIJAS", {}).get("ENTIDAD", [])
    if isinstance(h, dict): h = [h]
    for x in h:
        res.update(collect_ent_codes(x))
    return res

retained_ent_codes = collect_ent_codes(filtered_root_ent)
print(f"Total retained entities: {len(retained_ent_codes)}")

# 2. Filter DETERMINACIONES (Exclude Catálogo de Protección: 0000000541)
print("Filtering DETERMINACIONES...")
all_top_dets = tramite["DETERMINACIONES"]["DETERMINACION"]
if isinstance(all_top_dets, dict):
    all_top_dets = [all_top_dets]

filtered_top_dets = []
for d in all_top_dets:
    if d.get("@codigo") != "0000000541":  # Strip Catálogo de Protección
        filtered_top_dets.append(d)

filtered_determinaciones = {
    "DETERMINACION": filtered_top_dets
}

def collect_det_codes(node):
    res = {node["@codigo"]}
    h = node.get("HIJAS", {}).get("DETERMINACION", [])
    if isinstance(h, dict): h = [h]
    for x in h:
        res.update(collect_det_codes(x))
    return res

retained_det_codes = set()
for d in filtered_top_dets:
    retained_det_codes.update(collect_det_codes(d))
print(f"Total retained determinations: {len(retained_det_codes)}")

# 3. Filter CONDICIONES-URBANISTICAS
print("Filtering CONDICIONES-URBANISTICAS...")
all_conds = tramite["CONDICIONES-URBANISTICAS"]["CONDICION-URBANISTICA"]
filtered_conds = []

for c in all_conds:
    cod = c.get("CODIGO", {})
    e_code = cod.get("ENTIDAD", {}).get("@entidad")
    d_code = cod.get("DETERMINACION", {}).get("@determinacion")
    
    # Keep condition if entity is retained AND determination is not in heritage catalog
    if e_code in retained_ent_codes and (d_code in retained_det_codes or d_code is None or d_code == "7777777777"):
        filtered_conds.append(c)

print(f"Total retained conditions: {len(filtered_conds)} (out of {len(all_conds)})")

# 4. Assemble stripped FIP structure
stripped_data = {
    "FIP": {
        "@FECHA": fip.get("@FECHA", "2015-08-11"),
        "@PAIS": fip.get("@PAIS", "ES"),
        "@SRS": fip.get("@SRS", "EPSG:23030"),
        "@VERSION": fip.get("@VERSION", "2.0"),
        "TRAMITE": {
            "@codigo": tramite.get("@codigo"),
            "@tipoTramite": tramite.get("@tipoTramite"),
            "UNIDADES": tramite.get("UNIDADES", {}),
            "ADSCRIPCIONES": tramite.get("ADSCRIPCIONES", {}),
            "DOCUMENTOS": {"DOCUMENTO": []},
            "ENTIDADES": filtered_entidades,
            "DETERMINACIONES": filtered_determinaciones,
            "CONDICIONES-URBANISTICAS": {
                "CONDICION-URBANISTICA": filtered_conds
            }
        }
    }
}

# 5. Save stripped JSON
print(f"Writing output to {dst_path}...")
with open(dst_path, "w", encoding="utf-8") as f:
    json.dump(stripped_data, f, indent=2, ensure_ascii=False)

out_size = os.path.getsize(dst_path)
t1 = time.time()
print(f"Done in {t1 - t0:.2f} seconds!")
print(f"Output file size: {out_size:,} bytes ({out_size / (1024 * 1024):.2f} MB)")
