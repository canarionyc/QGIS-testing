-- A) Largest suspected disguised villas (2_agriculture + swimming_pool 10-150 m2)
SELECT reference, municipio, enp_name, zone, bld_m2, max_pool_m2, min_pool_dist_m, ge3d_url
FROM tenerife_coast.v_fraud_agri_with_pool
WHERE pool_size_class = 'swimming_pool'
LIMIT 25;

-- B) All Stage 3 VLM confirmed dwellings in Protected Natural Areas
SELECT * FROM tenerife_coast.v_enp_confirmed_viviendas;

-- C) Unmapped candidate hotspots by parcel
SELECT municipio, parcel_rc, etiqueta AS zone, COUNT(*) AS n_candidates,
       ROUND(SUM(area_m2)::numeric, 0) AS total_area_m2
FROM tenerife_coast.stage2_pending_vlm
WHERE COALESCE(parcel_rc, '') <> ''
GROUP BY municipio, parcel_rc, etiqueta
ORDER BY n_candidates DESC
LIMIT 15;

-- D) Spatial join: Stage 2 pending buildings inside or within 100 m of any Natural Reserve
SELECT c.global_det_id, c.municipio, r.nombre AS reserve_name, r.categoria,
       ROUND(ST_Distance(c.geom, r.geom)::numeric, 1) AS dist_m,
       ROUND(c.area_m2::numeric, 1) AS area_m2
FROM tenerife_coast.stage2_pending_vlm c
         JOIN tenerife_coast.eennpp_tenerife r
              ON r.categoria LIKE 'Reserva Natural%'
                  AND ST_DWithin(c.geom, r.geom, 100)
ORDER BY dist_m, c.area_m2 DESC
LIMIT 30;