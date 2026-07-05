
import os
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from flask import request,jsonify
# 加载环境变量.env中的变量
load_dotenv()
url = os.getenv("DATABASE_URL")
connection = psycopg2.connect(url)

def get_hospitals():
    """获取所有医院/救援点列表"""
    try:
        cur = connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("""
            SELECT id, name, address, city, telephone,
                   ST_X(geometry) as longitude, ST_Y(geometry) as latitude
            FROM hospitals
            ORDER BY name
        """)
        rows = cur.fetchall()
        cur.close()
        result = []
        for row in rows:
            result.append(
                {
                    "id": row["id"],
                    "name": row["name"],
                    "address": row["address"],
                    "city": row["city"],
                    "telephone": row["telephone"],
                    "longitude": float(row["longitude"]),
                    "latitude": float(row["latitude"]),
                }
            )
        return jsonify({"code": 200, "data": result})
    except Exception as e:
        return jsonify({"code": 500, "error": str(e)}), 500
