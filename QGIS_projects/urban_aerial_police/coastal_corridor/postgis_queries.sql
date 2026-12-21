-- Urban Aerial Police - South & West Tenerife Coastal Corridor
-- PostGIS Workbench Views & Sample Queries (pgAdmin / DBeaver / VS Code SQL)
-- Database: urban_aerial_police | Schema: tenerife_coast | CRS: EPSG:4083

CREATE SCHEMA IF NOT EXISTS tenerife_coast;

-- 1. View: Suspected disguised residential villas declared as 2_agriculture
DROP VIEW IF EXISTS tenerife_coast.v_fraud_agri_with_pool;
CREATE VIEW tenerife_coast.v_fraud_agri_with_pool AS
SELECT
    reference,
    municipio,
    codmun,
    enp_name,
    enp_cat,
    "ETIQUETA" AS zone,
    ROUND(area_m2::numeric, 1) AS bld_m2,
    pool_count_25m,
    ROUND(max_pool_m2::numeric, 1) AS max_pool_m2,
    pool_size_class,
    ROUND(min_pool_dist_m::numeric, 1) AS min_pool_dist_m,
    ge3d_url,
    gmaps_url,
    catastro_url,
    geom
FROM tenerife_coast.agri_pool_suspects
ORDER BY (COALESCE(enp_name, '') <> '') DESC,
         (pool_size_class = 'swimming_pool') DESC,
         max_pool_m2 DESC;

-- 2. View: Stage 3 VLM confirmed dwellings inside Protected Natural Areas (ENP)
DROP VIEW IF EXISTS tenerife_coast.v_enp_confirmed_viviendas;
CREATE VIEW tenerife_coast.v_enp_confirmed_viviendas AS
SELECT
    global_det_id,
    municipio,
    enp_name,
    enp_cat,
    "ETIQUETA" AS zone,
    ROUND(area_m2::numeric, 1) AS area_m2,
    parcel_rc,
    place_context,
    ROUND(COALESCE(near_pool_25m_m2, 0)::numeric, 1) AS near_pool_25m_m2,
    ROUND(vlm_confidence::numeric, 2) AS vlm_confidence,
    reason_es,
    ge3d_url,
    gmaps_url,
    catastro_url,
    geom
FROM tenerife_coast.stage3_enp_vlm
WHERE vlm_class = 'vivienda'
ORDER BY enp_name, area_m2 DESC;

-- 3. View: Municipality-by-municipality scoreboard
DROP VIEW IF EXISTS tenerife_coast.v_municipality_scoreboard;
CREATE VIEW tenerife_coast.v_municipality_scoreboard AS
WITH s0 AS (
    SELECT codmun,
           COUNT(*) AS s0_sr_blds,
           COUNT(*) FILTER (WHERE "currentUse" = '1_residential') AS s0_residential,
           COUNT(*) FILTER (WHERE "currentUse" = '2_agriculture') AS s0_agriculture,
           COUNT(*) FILTER (WHERE COALESCE(enp_name, '') <> '') AS s0_enp_blds
    FROM tenerife_coast.catastro_sr_buildings
    GROUP BY codmun
),
s2 AS (
    SELECT codmun,
           COUNT(*) AS s2_total,
           COUNT(*) FILTER (WHERE prefilter_tag = 'pending_vlm') AS s2_pending_vlm,
           COUNT(*) FILTER (WHERE prefilter_tag = 'hsv_ghost_pool') AS s2_hsv_pools,
           COUNT(*) FILTER (WHERE COALESCE(enp_name, '') <> '' AND prefilter_tag = 'pending_vlm') AS s2_enp_pending
    FROM tenerife_coast.stage2_candidates_p90
    GROUP BY codmun
),
ag AS (
    SELECT codmun,
           COUNT(*) AS agri_with_pool_25m,
           COUNT(*) FILTER (WHERE pool_size_class = 'swimming_pool') AS agri_with_swim_pool
    FROM tenerife_coast.agri_pool_suspects
    GROUP BY codmun
)
SELECT
    z.codmun,
    z.municipio,
    ROUND(z.coastal_km2::numeric, 1) AS coastal_km2,
    COALESCE(s0.s0_sr_blds, 0) AS s0_sr_blds,
    COALESCE(s0.s0_residential, 0) AS s0_residential,
    COALESCE(s0.s0_agriculture, 0) AS s0_agriculture,
    COALESCE(s0.s0_enp_blds, 0) AS s0_enp_blds,
    COALESCE(ag.agri_with_pool_25m, 0) AS agri_with_pool_25m,
    COALESCE(ag.agri_with_swim_pool, 0) AS agri_with_swim_pool,
    COALESCE(s2.s2_total, 0) AS s2_total,
    COALESCE(s2.s2_pending_vlm, 0) AS s2_pending_vlm,
    COALESCE(s2.s2_enp_pending, 0) AS s2_enp_pending
FROM tenerife_coast.coastal_zones z
LEFT JOIN s0 ON s0.codmun = z.codmun
LEFT JOIN s2 ON s2.codmun = z.codmun
LEFT JOIN ag ON ag.codmun = z.codmun
ORDER BY COALESCE(s2.s2_pending_vlm, 0) DESC;

-- ---------------------------------------------------------------------------
-- SAMPLE AD-HOC QUERIES (copy-paste into workbench)
-- ---------------------------------------------------------------------------

-- A) Largest suspected disguised villas (2_agriculture + swimming_pool 10-150 m2)
SELECT reference, municipio, enp_name, zone, bld_m2, max_pool_m2, min_pool_dist_m, ge3d_url
FROM tenerife_coast.v_fraud_agri_with_pool
WHERE pool_size_class = 'swimming_pool'
LIMIT 25;

-- B) All Stage 3 VLM confirmed dwellings in Protected Natural Areas
SELECT * FROM tenerife_coast.v_enp_confirmed_viviendas;

-- C) Unmapped candidate hotspots by parcel
SELECT municipio, parcel_rc, "ETIQUETA" AS zone, COUNT(*) AS n_candidates,
       ROUND(SUM(area_m2)::numeric, 0) AS total_area_m2
FROM tenerife_coast.stage2_pending_vlm
WHERE COALESCE(parcel_rc, '') <> ''
GROUP BY municipio, parcel_rc, "ETIQUETA"
ORDER BY n_candidates DESC
LIMIT 15;

-- D) Spatial join: Stage 2 pending buildings inside or within 100 m of any Natural Reserve
SELECT c.global_det_id, c.municipio, r.nombre AS reserve_name, r.categoria,
       ROUND(ST_Distance(c.geom, ST_Transform(r.geom, 4083))::numeric, 1) AS dist_m,
       ROUND(c.area_m2::numeric, 1) AS area_m2
FROM tenerife_coast.stage2_pending_vlm c
JOIN tenerife_coast.eennpp_tenerife r
  ON r.categoria LIKE 'Reserva Natural%'
 AND ST_DWithin(c.geom, r.geom, 100)
ORDER BY dist_m, c.area_m2 DESC
LIMIT 30;
