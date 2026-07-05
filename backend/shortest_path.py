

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


def shortest_path():
    """
    调用 PostgreSQL find_shortest_path 函数计算最短路径
    参数: start_lon, start_lat, end_lon, end_lat
    返回: geojson, total_distance_m, total_distance_km, segment_count
    """
    try:
        start_lon = float(request.args.get("start_lon"))
        start_lat = float(request.args.get("start_lat"))
        end_lon = float(request.args.get("end_lon"))
        end_lat = float(request.args.get("end_lat"))

        cur = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            """
            SELECT
                ST_AsGeoJSON(geom) AS geojson,
                total_distance_m,
                total_distance_km,
                segment_count
            FROM find_shortest_path(%s, %s, %s, %s)
        """,
            (start_lon, start_lat, end_lon, end_lat),
        )
        row = cur.fetchone()
        cur.close()

        if not row or not row["geojson"]:
            return jsonify(
                {"code": 404, "error": "未找到有效路径，请检查起终点位置"}
            ), 404

        return jsonify(
            {
                "code": 200,
                "data": {
                    "geojson": json.loads(row["geojson"]),
                    "total_distance_m": float(row["total_distance_m"])
                    if row["total_distance_m"]
                    else 0,
                    "total_distance_km": float(row["total_distance_km"])
                    if row["total_distance_km"]
                    else 0,
                    "segment_count": int(row["segment_count"])
                    if row["segment_count"]
                    else 0,
                },
            }
        )

    except Exception as e:
        return jsonify({"code": 500, "error": str(e)}), 500