
from flask_cors import CORS
from flask import Flask, jsonify
from all_typhoon import get_all_typhoon
from typhoon_track import get_typhoon_track
from disaster_points  import get_disaster_points,add_disaster_point,delete_disaster_point
from hospitals import get_hospitals
from shortest_path import shortest_path
from rescue_analysis import rescue_analysis

app = Flask(__name__)
CORS(app)  # 允许跨域


@app.route("/")
def home():
    return "hello world"

# 实现台风路径
@app.route("/typhoon_track/<tybh>")
def Get_Typhoon_Track(tybh):
    return jsonify(get_typhoon_track(tybh))

# 实现台风信息表格
@app.route("/all_typhoon")
def Get_All_Typhoon():
    return jsonify(get_all_typhoon())


#受灾点 CRUD 
@app.route("/disaster_points", methods=["GET"])
def Get_Disaster_Points():
    return get_disaster_points()

@app.route("/disaster_points", methods=["POST"])
def Add_Disaster_Point():
   return add_disaster_point()

@app.route("/disaster_points/<int:point_id>", methods=["DELETE"])
def Delete_Disaster_Point(point_id):
    return delete_disaster_point(point_id)
#医院/救援点 
@app.route("/hospitals", methods=["GET"])
def Get_Hospitals():
    return get_hospitals()
# 最短路径 
@app.route("/shortest_path", methods=["GET"])
def Shortest_Path():
    return shortest_path()

# 救援点分析（缓冲区 + 叠置分析） 
@app.route("/rescue_analysis", methods=["POST"])
def Rescue_Analysis():
    return rescue_analysis()

if __name__ == "__main__":
    # app.run(debug=True)
    app.run(debug=True, host="127.0.0.1", port=5000)
