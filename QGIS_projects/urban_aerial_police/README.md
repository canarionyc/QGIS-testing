# Urban Aerial Police — Satellite "Police" for Urban Planning Laws

**Sources:**
- Google Doc: [AI in Computational Architecture](https://docs.google.com/document/d/1W07Xbj09Lb6DK4Zm47ZDpuhgEU3Tv1wZPQPVZPdvUBA/edit)
- Original Gemini Chat: https://gemini.google.com/app/2fe8009da886c8ce

## Project Idea (Prompt Context)

Go beyond LLMs to neural surrogates that understand non-verbal architectural and spatial relationships: build a satellite "police" of urban planning laws—detecting cemented or asphalted surfaces in rural areas (*suelo rústico*) and, conversely, underutilized urban land (*suelo urbano*).

## Approach: Non-LLM Vision & Geospatial Foundation Models

This project is an ideal candidate for **non-LLM vision and geospatial foundation models**, and does not require training a massive model from scratch. The heavy lifting is already done by frozen, self-supervised encoders that read geometry, materials, and visual structure directly, allowing the problem to be solved with lightweight Python pipelines (lightweight enough to prototype on a single workstation or a free GPU notebook).

Detecting paved or cemented surfaces in *suelo rústico* and underutilized lots in *suelo urbano* is essentially a **spatial diff** between two layers: official zoning polygons and physical land-cover embeddings. Instead of asking a vision-language model to "look at" tiles one by one, you can use **Geospatial Foundation Models (GFMs)** and segmentation backbones that operate directly on imagery:

- **Coarse Screening (10 m resolution, zero training): AlphaEarth Foundations** (available via Google Earth Engine) provides pre-computed, annual 10 m global embedding fields that encode surface material, vegetation, and built-up signals without needing labeled datasets. By sampling embeddings inside official zoning polygons—such as GRAFCAN's OpenData layers for *suelo rústico* (SRPAG, SRAR) versus *suelo urbano* (SUCO, SUNC)—a simple scikit-learn classifier or anomaly detector can flag rural parcels whose embedding vector suddenly shifts toward "impervious/concrete," or urban parcels that still read as bare earth/scrub.
- **High-Resolution Verification (25 cm orthophotos):** 10 m satellite pixels will miss a small illegal concrete slab or an empty urban infill lot. Once the coarse pass (or a direct zoning filter) narrows your search area, run **DINOv3** (Meta's self-supervised vision backbone) or **segment-geospatial (SamGeo)** over high-resolution PNOA or GRAFCAN orthophotos.
  - **DINOv3** extracts dense, pixel-level features without needing text labels; you only need to label a handful of patches (asphalt, concrete slab, volcanic soil, tilled agricultural land, roof) and train a tiny linear head on top of the frozen encoder to get clean impervious-surface masks.
  - **segment-geospatial** (supporting SAM 2 and 3 in Python) converts those detections directly into vector polygons (GeoJSON/GeoPackage) so you can compute exact paved square meters per cadastral parcel.
- **Change Detection Over Time:** If you want to catch *new* infractions rather than historic ones, open-weight multi-temporal models like **Clay v1.5** or **Prithvi-EO-2.0** let you compare embedding vectors of the same parcel across two dates—flagging structural land-cover changes automatically.

## Quick Stack Summary

| Component | Details |
| --- | --- |
| **Core Non-LLM Backbone** | AlphaEarth / Clay v1.5 (coarse) + DINOv3 or SamGeo (fine) |
| **Open Geospatial / Data Input** | GRAFCAN zoning (SUCO, SUNC, SRPAG) + PNOA / Sentinel-2 |
| **Output** | GeoPackage of flagged parcels with % impervious area |

## Next Steps / Prototype Question

- Define a target municipality for the initial satellite zoning check.
