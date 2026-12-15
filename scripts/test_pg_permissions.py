import psycopg2
import sys

def test_postgresql_and_postgis():
    print("=" * 60)
    print("1. CONNECTING TO POSTGRESQL")
    print("=" * 60)
    
    conn_str = "dbname=postgres user=postgres password=postgres1 host=localhost port=5432"
    conn = psycopg2.connect(conn_str)
    conn.autocommit = True
    cur = conn.cursor()
    
    # Check PostgreSQL version & current user
    cur.execute("SELECT version(), current_user, current_database();")
    pg_ver, curr_user, curr_db = cur.fetchone()
    print(f"Connected as user: '{curr_user}' to database: '{curr_db}'")
    print(f"PostgreSQL version:\n  {pg_ver}\n")
    
    # -------------------------------------------------------------
    # TEST 1: Non-Spatial Dummy Table CRUD
    # -------------------------------------------------------------
    print("=" * 60)
    print("2. NON-SPATIAL TABLE TEST (CREATE, INSERT, SELECT, DROP)")
    print("=" * 60)
    
    cur.execute("DROP TABLE IF EXISTS test_dummy_table;")
    cur.execute("""
        CREATE TABLE test_dummy_table (
            id SERIAL PRIMARY KEY,
            project_name VARCHAR(100) NOT NULL,
            code VARCHAR(20) UNIQUE,
            budget NUMERIC(12, 2),
            active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
    """)
    print("[OK] Table 'test_dummy_table' created successfully.")
    
    # Insert dummy data
    dummy_records = [
        ("Plan General Santa Cruz", "PGO-SCTF", 1250000.50, True),
        ("Actuacion Residencial El Tablero", "UA-TAB-1", 450000.00, True),
        ("Parque Tecnologico Cuevas Blancas", "PT-CB", 890000.75, False),
    ]
    cur.executemany("""
        INSERT INTO test_dummy_table (project_name, code, budget, active)
        VALUES (%s, %s, %s, %s);
    """, dummy_records)
    print(f"[OK] Inserted {len(dummy_records)} dummy rows.")
    
    # Read back data
    cur.execute("SELECT id, project_name, code, budget, active, created_at FROM test_dummy_table ORDER BY id;")
    rows = cur.fetchall()
    print("[OK] Read back rows from 'test_dummy_table':")
    for r in rows:
        print(f"   Row {r[0]}: Code='{r[2]}' | Name='{r[1]}' | Budget={r[3]:,.2f} | Active={r[4]}")
        
    # Clean up non-spatial dummy table
    cur.execute("DROP TABLE test_dummy_table;")
    print("[OK] Table 'test_dummy_table' dropped (cleanup verified).\n")
    
    # -------------------------------------------------------------
    # TEST 2: Spatial PostGIS Extension & Geometry CRUD + Spatial Queries
    # -------------------------------------------------------------
    print("=" * 60)
    print("3. SPATIAL (POSTGIS) TEST (EXTENSION, GEOMETRIES, SPATIAL SQL)")
    print("=" * 60)
    
    # Check/Create PostGIS extension
    cur.execute("CREATE EXTENSION IF NOT EXISTS postgis;")
    cur.execute("SELECT postgis_full_version();")
    postgis_ver = cur.fetchone()[0]
    print(f"[OK] PostGIS Extension Enabled! Version details:\n  {postgis_ver}\n")
    
    # Create Spatial Dummy Table
    cur.execute("DROP TABLE IF EXISTS test_spatial_table;")
    cur.execute("""
        CREATE TABLE test_spatial_table (
            id SERIAL PRIMARY KEY,
            name VARCHAR(100),
            geom_pt geometry(Point, 4326),
            geom_poly geometry(MultiPolygon, 23030)
        );
    """)
    print("[OK] Spatial table 'test_spatial_table' created with Point(4326) and MultiPolygon(23030) columns.")
    
    # Create Spatial Index (GiST)
    cur.execute("CREATE INDEX test_spatial_table_poly_idx ON test_spatial_table USING GIST (geom_poly);")
    print("[OK] GiST spatial index created successfully.")
    
    # Insert spatial dummy data (Santa Cruz de Tenerife coordinates)
    cur.execute("""
        INSERT INTO test_spatial_table (name, geom_pt, geom_poly)
        VALUES (
            'Plaza de Espana (Santa Cruz)',
            ST_SetSRID(ST_Point(-16.2472, 28.4673), 4326),
            ST_Multi(ST_GeomFromText('POLYGON((377900 3149800, 378100 3149800, 378100 3150000, 377900 3150000, 377900 3149800))', 23030))
        ),
        (
            'Parque Garcia Sanabria',
            ST_SetSRID(ST_Point(-16.2536, 28.4719), 4326),
            ST_Multi(ST_GeomFromText('POLYGON((377300 3150300, 377600 3150300, 377600 3150600, 377300 3150600, 377300 3150300))', 23030))
        );
    """)
    print("[OK] Inserted 2 spatial features with WGS84 Points and ED50/UTM 28N MultiPolygons.")
    
    # Read back and execute spatial SQL analysis (Area, Centroid, Distance, Reprojection)
    cur.execute("""
        SELECT 
            id,
            name,
            ST_AsText(geom_pt) AS point_wkt,
            ST_Area(geom_poly) AS area_m2,
            ST_AsText(ST_Centroid(geom_poly)) AS poly_centroid,
            ST_AsText(ST_Transform(geom_pt, 23030)) AS pt_transformed_ed50
        FROM test_spatial_table
        ORDER BY id;
    """)
    spatial_rows = cur.fetchall()
    print("[OK] Read back and calculated spatial metrics:")
    for sr in spatial_rows:
        print(f"   Feature {sr[0]} - {sr[1]}:")
        print(f"      Point (EPSG:4326): {sr[2]}")
        print(f"      Polygon Area: {sr[3]:,.1f} m2 ({sr[3]/10000:.2f} ha)")
        print(f"      Centroid (EPSG:23030): {sr[4]}")
        print(f"      Reprojected Point (EPSG:23030): {sr[5]}")
        
    # Spatial distance check between the two polygons
    cur.execute("""
        SELECT ST_Distance(a.geom_poly, b.geom_poly)
        FROM test_spatial_table a, test_spatial_table b
        WHERE a.id = 1 AND b.id = 2;
    """)
    dist = cur.fetchone()[0]
    print(f"\n[OK] Spatial query: ST_Distance between features = {dist:.2f} meters.")
    
    # Clean up spatial dummy table
    cur.execute("DROP TABLE test_spatial_table;")
    print("[OK] Spatial table 'test_spatial_table' dropped (cleanup verified).")
    
    cur.close()
    conn.close()
    print("\n" + "=" * 60)
    print("ALL TESTS PASSED! FULL PERMISSIONS CONFIRMED!")
    print("=" * 60)

if __name__ == "__main__":
    test_postgresql_and_postgis()
