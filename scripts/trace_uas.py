import json

p = r"C:\dev\QGIS-testing\data\Santa Cruz de Tenerife\PGO_20150811\fip.json"
with open(p, "r", encoding="utf-8", errors="ignore") as f:
    data = json.load(f)

def find_paths(node, path=[]):
    curr_name = node.get("@nombre", "")
    curr_clave = node.get("@clave", "")
    curr_code = node.get("@codigo", "")
    new_path = path + [f"{curr_code} ({curr_clave}: {curr_name})"]
    
    # Check if this node is a UA or Ámbito or Sector
    is_ua = any(k in curr_name.upper() for k in ["UNIDAD DE ACTUACI", "UA-", "UA "]) or any(k in curr_clave.upper() for k in ["UA-", "UA_"])
    is_amb = "AMB" in curr_clave.upper() or "ÁMBITO" in curr_name.upper() or "AMBITO" in curr_name.upper()
    is_sector = "SECTOR" in curr_name.upper() or "SEC-" in curr_clave.upper()
    
    res = []
    if is_ua or is_amb or is_sector:
        res.append((curr_code, curr_clave, curr_name, path))
    
    hijas = node.get("HIJAS", {}).get("ENTIDAD", [])
    if isinstance(hijas, dict):
        hijas = [hijas]
    for h in hijas:
        res.extend(find_paths(h, new_path))
    return res

root_ent = data["FIP"]["TRAMITE"]["ENTIDADES"]["ENTIDAD"]
matches = find_paths(root_ent)
print(f"Total matching UA/AMB/SECTOR entities: {len(matches)}")

# Count by top branch
branch_counts = {}
for m in matches:
    if len(m[3]) > 1:
        top_branch = m[3][1]
    elif len(m[3]) == 1:
        top_branch = m[3][0]
    else:
        top_branch = "Self/Root"
    branch_counts[top_branch] = branch_counts.get(top_branch, 0) + 1

for b, c in branch_counts.items():
    print(f"Branch: {b} -> {c} items")

print("\nSample matches:")
for m in matches[:15]:
    print(f"{m[0]}: {m[1]} | {m[2]} (Parent: {m[3][-1] if m[3] else 'Root'})")
