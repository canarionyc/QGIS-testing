# BIC Catalog — Sorting a *Bienes de Interés Cultural* Catalog

**Sources:**
- Google Doc: [AI in Computational Architecture](https://docs.google.com/document/d/1W07Xbj09Lb6DK4Zm47ZDpuhgEU3Tv1wZPQPVZPdvUBA/edit)
- Original Gemini Chat: https://gemini.google.com/app/2fe8009da886c8ce

## Project Idea (Prompt Context)

Go beyond LLMs to neural surrogates that understand non-verbal architectural relationships: sort out a catalog of BIC (*Bienes de Interés Cultural*) consisting of a set of PDFs with photos, descriptions, and locations of historical buildings.

## Approach: Non-LLM Vision Foundation Models & Visual-First Pipeline

This project is an ideal candidate for **non-LLM vision and geospatial foundation models**, and does not require training a massive model from scratch. The heavy lifting is already done by frozen, self-supervised encoders that read geometry, materials, and visual structure directly, allowing the problem to be solved with lightweight Python pipelines (lightweight enough to prototype on a single workstation or a free GPU notebook).

Traditional PDF pipelines destroy architectural catalogs: they strip out the text via OCR, discard the photographs, and lose the relationship between a building's facade, its floor plan, and its location. To sort a BIC archive by **non-verbal architectural relationships** (typology, masonry, roof geometry, proportion, urban siting), split the pipeline into two layers (plus spatial structuring):

- **Visual-First Indexing (No Brittle OCR):** Use a late-interaction visual retrieval model like **ColPali** or **ColQwen**. Rather than parsing text and trying to caption photos, these models embed every PDF page directly as an image into patch-level vectors. That means you can search across text, maps, plans, and photographs simultaneously without breaking the document layout.
- **Pure Non-Verbal Typology Clustering:** Extract the building photographs (and any drawings/plans) from the PDFs and pass them through a frozen **DINOv3** encoder. Because DINOv3 is trained purely via self-supervised visual distillation—with no language bias—its embedding space groups buildings by **geometry, texture, proportion, and structural elements** (e.g., clustering Canarian wooden balconies, stone portals, or courtyard typologies together even if the PDF descriptions use inconsistent historical terminology). Projecting those vectors with UMAP lets you visually map the entire catalog as a morphological atlas.
- **Spatial & Structured Graph:** Once visual clusters are formed, use a lightweight VLM pass strictly for structured extraction (JSON: coordinates/address, protection category, century, state of conservation) so every PDF becomes a node in a spatial database (GeoPackage / PostGIS) linked to its visual embedding vector.

## Quick Stack Summary

| Component | Details |
| --- | --- |
| **Core Non-LLM Backbone** | ColPali / ColQwen (page search) + DINOv3 (visual clustering) |
| **Open Geospatial / Data Input** | Raw BIC PDFs (photos, plans, text, locations) |
| **Output** | Morphological visual map + georeferenced searchable database |

## Next Steps / Prototype Question

- Gather a sample folder of BIC PDFs to test indexing, DINOv3 clustering, and spatial extraction.
