An **ablation** (or *ablation study*) in machine learning is **systematically removing or turning off one component of your pipeline at a time** and measuring how accuracy or speed changes.

The term comes from neuroscience — removing a part to prove what job it actually does.

**In your Urban Aerial Police pipeline, an ablation table compares:**
- **Stage 0 only (GIS + Catastro):** Baseline — shows how many unmapped encroachments pure vector GIS misses.
- **Without Stage 3 (no VLM):** Shows how many false positives (e.g. plastic greenhouses or water tanks) slip through when you remove the VLM auditor.
- **Without Stage 1 (no GEE embeddings):** Shows the runtime/cost explosion of running high-res DINOv3 + SAM over all of South Tenerife without coarse triage.
- **Full pipeline (Stages 0–3):** Final precision, recall, and compute time.

For a school assignment, a 4-row ablation table is the cleanest way to **prove each AI layer earns its keep** instead of being bolted on for hype.