import psycopg2


def get_typhoon_track(tybh):
    conn = psycopg2.connect(
        database="gis617",
        user="postgres",
        password="123456",
        host="localhost",
        port="5432",
    )
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM typhoon_track WHERE tybh = %s and forecast_validity=0;", (tybh,))

    results = cursor.fetchall()

    response = {
        "code": 200,
        "message": "success",
        "data": [
            {
                "id": row[0],
                "tybh": row[1],
                "name_zh": row[2],
                "curren_time": row[4],
                "lat": row[7],
                "lon": row[8],
                "wind_speed": row[9],
                "pressure": row[10],
                "typhoon_level": row[11],
                "redius_7_ne": row[12],
                "redius_7_se": row[13],
                "redius_7_sw": row[14],
                "redius_7_nw": row[15],
                "redius_10_nw": row[16],
                "redius_12_ne": row[17],
                "redius_12_se": row[18],
                "redius_12_nw": row[19],
            }
            for row in results  # 列表推导式
        ],
        "total": len(results),
    }

    cursor.close()
    conn.close()
    return response
