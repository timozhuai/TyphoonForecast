import psycopg2


def get_all_typhoon():
    # 创建连接对象
    conn = psycopg2.connect(
        database="gis617",
        user="postgres",
        password="123456",
        host="localhost",
        port="5432",
    )
    # 创建游标对象
    cursor = conn.cursor()
    cursor.execute(
        "SELECT DISTINCT tybh,zh_name,en_name FROM typhoon_track ORDER BY tybh;"
    )
    results = cursor.fetchall()

    response = {
        "code": 200,
        "message": "success",
        "data": [
            {
                "tybh": row[0],
                "zh_name": row[1],
                "en_name": row[2],
            }
            for row in results  # 列表推导式
        ],
        "total": len(results),
    }

    # conn.commit()
    cursor.close()
    conn.close()
    return response
