import os
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from flask import request,jsonify
# 加载环境变量.env中的变量
load_dotenv()
url = os.getenv("DATABASE_URL")
connection = psycopg2.connect(url)

def get_disaster_points():
    """获取所有受灾点列表"""
    try:
        cur = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT id, name, description, severity,
                   ST_X(geom) as longitude, ST_Y(geom) as latitude,
                   report_time, status, reporter, phone
            FROM disaster_points
            ORDER BY report_time DESC
        """)
        rows = cur.fetchall()
        cur.close()
        result = []
        for row in rows:
            result.append(
                {
                    "id": row["id"],
                    "name": row["name"],
                    "description": row["description"],
                    "severity": row["severity"],
                    "longitude": float(row["longitude"]),
                    "latitude": float(row["latitude"]),
                    "report_time": row["report_time"].isoformat()
                    if row["report_time"]
                    else None,
                    "status": row["status"],
                    "reporter": row["reporter"],
                    "phone": row["phone"],
                }
            )
        return jsonify({"code": 200, "data": result})
    except Exception as e:
        # 增加HTTP响应状态码
        return jsonify({"code": 500, "error": str(e)}), 500
    

def add_disaster_point():
    """新增受灾点"""
    try:
        data = request.get_json()
        name = data.get("name")
        lon = float(data["longitude"]) #必填字段
        lat = float(data["latitude"]) #必填字段
        severity = data.get("severity", "一般")
        description = data.get("description", "")
        reporter = data.get("reporter", "")
        phone = data.get("phone", "")

        cur = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            """
            INSERT INTO disaster_points (name, description, severity, reporter, phone, geom)
            VALUES (%s, %s, %s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326))
            RETURNING id, name, description, severity,
                      ST_X(geom) as longitude, ST_Y(geom) as latitude,
                      report_time, status, reporter, phone
        """,
            (name, description, severity, reporter, phone, lon, lat),
        )
        connection.commit()
        row = cur.fetchone()
        cur.close()

        result = {
            "id": row["id"],
            "name": row["name"],
            "description": row["description"],
            "severity": row["severity"],
            "longitude": float(row["longitude"]),
            "latitude": float(row["latitude"]),
            "report_time": row["report_time"].isoformat()
            if row["report_time"]
            else None,
            "status": row["status"],
            "reporter": row["reporter"],
            "phone": row["phone"],
        }
        return jsonify({"code": 200, "data": result})
    except Exception as e:
        connection.rollback()
        return jsonify({"code": 500, "error": str(e)}), 500



def delete_disaster_point(point_id):
    """删除受灾点"""
    try:
        cur = connection.cursor()
        cur.execute("DELETE FROM disaster_points WHERE id = %s", (point_id,))
        connection.commit()
        deleted = cur.rowcount
        cur.close()
        if deleted == 0:
            return jsonify({"code": 404, "error": "受灾点不存在"}), 404
        return jsonify({"code": 200, "message": "删除成功"})
    except Exception as e:
        connection.rollback()
        return jsonify({"code": 500, "error": str(e)}), 500