
import json
import os
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from flask import request,jsonify
# 加载环境变量.env中的变量
load_dotenv()
url = os.getenv("DATABASE_URL")
connection = psycopg2.connect(url)

def rescue_analysis():
    """
    救援点可达性分析
    1. 风险区 = ST_Union(预警点 + ST_Buffer)
    2. 安全区 = 海南省全境 - 风险区         ← 叠置分析
    3. 医院覆盖区 = 安全区 ∩ ST_Buffer(医院)  ← 叠置分析
    4. 可到达医院 = 安全区内距受灾点 buffer 内的医院
    返回: safe_zone_geojson, risk_zones_geojson, hospital_coverages,
          safe_hospitals, total_safe_hospitals, covering_count
    """


    try:
        data = request.get_json()
        disaster_id = data.get("disaster_id")
        warning_points = data.get("warning_points", [])  # [{lon, lat}, ...]
        warning_buffer = float(data.get("warning_buffer_m", 5000))  # 预警点缓冲半径(米)
        hospital_buffer = float(
            data.get("hospital_buffer_m", 10000)
        )  # 医院覆盖半径(米)

        # 校验受灾点
        cur = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        cur.execute("SELECT geom FROM bianjie LIMIT 1")
        bianjie_row = cur.fetchone()
        if not bianjie_row:
            return jsonify({"code": 404, "error": "海南省边界不存在"}), 404
        hainan_geom = bianjie_row["geom"]
        cur.execute(
            "SELECT id, name, ST_X(geom) as lon, ST_Y(geom) as lat FROM disaster_points WHERE id = %s",
            (disaster_id,),
        )
        disaster = cur.fetchone()
        if not disaster:
            cur.close()
            return jsonify({"code": 404, "error": "受灾点不存在"}), 404

        disaster_lon = float(disaster["lon"])
        disaster_lat = float(disaster["lat"])

        # ---- 1. 风险区 = ST_Union(ST_Buffer(预警点, warning_buffer)) ----
        if warning_points and len(warning_points) > 0:
            points_sql = ", ".join(
                [    
                    f"ST_Buffer(ST_SetSRID(ST_MakePoint({float(wp['lon'])}, {float(wp['lat'])}), 4326)::geography, {warning_buffer})::geometry"
                    for wp in warning_points
                ]
            )
            risk_query = f"SELECT ST_Union(ARRAY[{points_sql}]) as geom"
            cur.execute(risk_query)
            risk_row = cur.fetchone()
            has_risk = risk_row and risk_row["geom"] is not None
        else:
            has_risk = False

        # ---- 2. 安全区 = 海南省全境 - 风险区 ----
        if has_risk:
            cur.execute(
                """
                SELECT 
                    ST_Difference(
                        %s,
                        ST_Buffer(%s::geography, 0)::geometry
                ) AS safe_geom,
                    ST_AsGeoJSON(
                        ST_Difference(
                            %s,
                            ST_Buffer(%s::geography, 0)::geometry
                        ), 6
                ) as geojson
            """,
                (hainan_geom,risk_row["geom"],hainan_geom,risk_row["geom"]),
            )
        else:
               cur.execute(
                    """
                    SELECT 
                        %s AS safe_geom,
                        ST_AsGeoJSON(%s, 6) as geojson
                """,
        (hainan_geom, hainan_geom),
    )

        safe_row = cur.fetchone()
        safe_geom = safe_row["safe_geom"]
        safe_zone_geojson = (
            json.loads(safe_row["geojson"])
            if safe_row and safe_row["geojson"]
            else None
        )

        # 风险区 GeoJSON
        risk_zones_geojson = None
        if has_risk:
            cur.execute(
                "SELECT ST_AsGeoJSON(%s::geometry, 6) as geojson", (risk_row["geom"],)
            )
            risk_geojson_row = cur.fetchone()
            risk_zones_geojson = (
                json.loads(risk_geojson_row["geojson"]) if risk_geojson_row else None
            )

        # ---- 3. 救援区 = 安全区 ∩ ST_Buffer(医院) ----
        # 排除位于危险区内的医院
        if has_risk:
            cur.execute(
                """
                SELECT h.id, h.name, h.address,
                       ST_AsGeoJSON(
                           ST_Intersection(
                               %s,
                               ST_Buffer(h.geometry::geography, %s)::geometry
                           ), 6
                       ) as coverage_geojson
                FROM hospitals h
                WHERE ST_Within(
                    h.geometry,
                    %s
                )
                AND NOT ST_Intersects(h.geometry, %s)
            """,
                (safe_geom, hospital_buffer,hainan_geom,risk_row["geom"]),
            )
        else:
            cur.execute(
                """
                SELECT h.id, h.name, h.address,
                       ST_AsGeoJSON(
                           ST_Intersection(
                               %s,
                               ST_Buffer(h.geometry::geography, %s)::geometry
                           ), 6
                       ) as coverage_geojson
                FROM hospitals h
                WHERE ST_Within(
                    h.geometry,
                    %s
                )
            """,
                (safe_geom, hospital_buffer, hainan_geom),
            )
        hospital_coverages = []
        for row in cur.fetchall():
            geojson_str = row["coverage_geojson"]
            if geojson_str:
                hospital_coverages.append(
                    {
                        "id": row["id"],
                        "name": row["name"],
                        "address": row["address"],
                        "geojson": json.loads(geojson_str),
                    }
                )
        
        # ---- 4. 可到达医院 = 救援区内 & 距受灾点 hospital_buffer 内 & 不在危险区内 ----
        if has_risk:
            cur.execute(
                """
                SELECT h.id, h.name, h.address, h.city, h.telephone,
                       ST_X(h.geometry) as lon, ST_Y(h.geometry) as lat,
                       ST_Distance(h.geometry::geography,
                           ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
                       ) as distance_m
                FROM hospitals h
                WHERE ST_Within(
                    h.geometry,
                    %s
                )
                AND ST_DWithin(
                    h.geometry::geography,
                    ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                    %s
                )
                AND NOT ST_Intersects(h.geometry, %s)
                ORDER BY distance_m
            """,
                (disaster_lon, disaster_lat,hainan_geom,disaster_lon, disaster_lat, hospital_buffer, risk_row["geom"]),
            )
        else:
            cur.execute(
                """
                SELECT h.id, h.name, h.address, h.city, h.telephone,
                       ST_X(h.geometry) as lon, ST_Y(h.geometry) as lat,
                       ST_Distance(h.geometry::geography,
                           ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
                       ) as distance_m
                FROM hospitals h
                WHERE ST_Within(
                    h.geometry,
                    %s
                )
                AND ST_DWithin(
                    h.geometry::geography,
                    ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                    %s
                )
                ORDER BY distance_m
            """,
                (disaster_lon, disaster_lat,hainan_geom,disaster_lon, disaster_lat, hospital_buffer),
            )

        safe_hospitals = []
        for row in cur.fetchall():
            safe_hospitals.append(
                {
                    "id": row["id"],
                    "name": row["name"],
                    "address": row["address"],
                    "city": row["city"],
                    "telephone": row["telephone"],
                    "longitude": float(row["lon"]),
                    "latitude": float(row["lat"]),
                    "distance_km": round(float(row["distance_m"]) / 1000, 2),
                }
            )
        cur.close()

        return jsonify(
            {
                "code": 200,
                "data": {
                    "safe_zone_geojson": safe_zone_geojson,
                    "risk_zones_geojson": risk_zones_geojson,
                    "hospital_coverages": hospital_coverages,
                    "safe_hospitals": safe_hospitals,
                    "total_safe_hospitals": len(safe_hospitals),
                    "covering_count": len(hospital_coverages),
                    "disaster_point": {
                        "id": disaster["id"],
                        "name": disaster["name"],
                        "longitude": disaster_lon,
                        "latitude": disaster_lat,
                    },
                },
            }
        )

    except Exception as e:
        connection.rollback()
        return jsonify({"code": 500, "error": str(e)}), 500
