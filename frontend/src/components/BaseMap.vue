<template>
  <div class="basemap-container">
    <div id="map"></div>
    <div id="popuptyphoon" class="popup-card popup-typhoon"></div>
    <div id="popupalertsignal" class="popup-card popup-alert"></div>
  </div>
</template>

<script setup>
import 'ol/ol.css'
import Map from 'ol/Map'
import View from 'ol/View'
import TileLayer from 'ol/layer/Tile'
import XYZ from 'ol/source/XYZ'
import VectorLayer from 'ol/layer/Vector'
import { Vector as VectorSource } from 'ol/source'
import Feature from 'ol/Feature'
import Point from 'ol/geom/Point'
import { Style, Fill, Stroke, Circle, Icon } from 'ol/style'
import CircleStyle from 'ol/style/Circle'
import Overlay from 'ol/Overlay'
import { onMounted } from 'vue'
import { GeoJSON } from 'ol/format'
import { watch } from 'vue'
import { ref } from 'vue'
import LineString from 'ol/geom/LineString'
import Text from 'ol/style/Text'
import {Circle as geCircle,Polygon} from 'ol/geom'
import {fromLonLat} from 'ol/proj';
import OverviewMap from 'ol/control/OverviewMap'
import {getLength,getArea} from 'ol/sphere';
import Draw from 'ol/interaction/Draw'
import Interaction from 'ol/interaction/Interaction'
import { defaults as defaultControls } from 'ol/control/defaults'
import { FullScreen } from 'ol/control';
let map = null
let trackLayer=null
let timer
let isAnimation = true
let measureSource = new VectorSource({})
let measureLayer = new VectorLayer({ source: measureSource})
let drawInteraction1 = null
let drawInteraction2 = null
let querySource = new VectorSource({})
let queryLayer = new VectorLayer({ 
  source: querySource, 
  zIndex: 10,
  style: new Style({
    stroke: new Stroke({ color: '#ff0000', width: 3 }),
    fill: new Fill({ color: 'rgba(255, 0, 0, 0.1)' })
  })
})
let drawQuery = null
let currentQueryMode = null
let pointHandlerBound = false
let typhoonWarningRef = null
// 网络分析相关 - 使用 WMS 图层
let networkSource = new VectorSource({})
let networkLayer = new VectorLayer({
  source: networkSource,
  zIndex: 15,
  style: new Style({
    stroke: new Stroke({ color: '#0066ff', width: 4 }),
    fill: new Fill({ color: 'rgba(0, 102, 255, 0.15)' })
  })
})
// GeoServer WFS 路径矢量图层（替代 WMS，用 WFS 获取 GeoJSON 渲染）
let routeSource = new VectorSource({})
let routeVectorLayer = new VectorLayer({
  source: routeSource,
  zIndex: 20,
  style: new Style({
    stroke: new Stroke({ color: '#0066ff', width: 5, lineCap: 'round', lineJoin: 'round' }),
  })
})
let currentNetworkMode = null // 'route' | 'rescue'

// ===== 救援分析图层 =====
let rescueSource = new VectorSource({})
let rescueLayer = new VectorLayer({
  source: rescueSource,
  zIndex: 16,
})
// 获取 TyphoonWarning 组件实例的辅助函数，优先使用 prop 传入的引用
const getWarningInstance = () => {
  if (props.warningRef && props.warningRef.value) return props.warningRef.value
  if (typhoonWarningRef && typhoonWarningRef.value) return typhoonWarningRef.value
  return null
}
const basemap1 = "http://wprd0{1-4}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&style=7&x={x}&y={y}&z={z}"
const basemap2 = "http://wprd0{1-4}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&style=6&x={x}&y={y}&z={z}"

// ---- 弹窗辅助函数 ----
const getTyphoonLevelClass = (level) => {
  if (!level) return 'popup-level-blue'
  const num = parseInt(level)
  if (num >= 16) return 'popup-level-red'
  if (num >= 14) return 'popup-level-red'
  if (num >= 12) return 'popup-level-orange'
  if (num >= 10) return 'popup-level-yellow'
  if (num >= 8) return 'popup-level-blue'
  return 'popup-level-blue'
}

const extractPopupLevel = (headline) => {
  if (!headline) return ''
  const m = headline.match(/\[(.+?)\]/)
  if (!m) return ''
  const text = m[1]
  if (text.includes('特别严重') || text.includes('I级') || text.includes('Ⅰ级')) return '红色'
  if (text.includes('严重') || text.includes('II级') || text.includes('Ⅱ级')) return '橙色'
  if (text.includes('较重') || text.includes('较大') || text.includes('III级') || text.includes('Ⅲ级')) return '黄色'
  if (text.includes('一般') || text.includes('IV级') || text.includes('Ⅳ级')) return '蓝色'
  return ''
}

const extractProvince = (title) => {
  if (!title) return ''
  const m = title.match(/^(.+?(?:省|自治区|市))/)
  return m ? m[1] : ''
}

const typhoonLayers = {}
const animatedSet = ref(new Set())
let addlayer = false
const style =  (strong) => ( new Style({
        image: new Circle({
        fill: new Fill({
        color: judgeColorByWindLevel(strong),
      }),
        stroke: new Stroke({
        color: "#000",
        width: 1,
      }),
        radius: 6,
    }),
  }))
const flagStyle = new Style({
 image: new Icon({
  src:'/typhoon04.png',
  anchor: [0.5, 0.5],
  scale: 0.5
})
})
const tyCircleStyles={
      tyCircleStyle7: new Style({
          fill: new Fill({
              color: "rgb(230, 165, 53, 0.2)",
          }),
          stroke: new Stroke({
              color: "rgb(230, 165, 53)",
              width: 1,
          }),
          text: new Text({
              font: "bold 14px 微软雅黑",
              text: "七级风圈",
              offsetX: 10,
              offsetY: 15,
              fill: new Fill({
                  color: "rgba(230, 165, 53)",
              }),
          }),
      }),
      tyCircleStyle10: new Style({
          fill: new Fill({
              color: "rgb(230, 165, 53, 0.5)",
          }),
          stroke: new Stroke({
              color: "rgb(230, 165, 53)",
              width: 1,
          }),
          text: new Text({
              font: "bold 14px 微软雅黑",
              text: "十级风圈",
              offsetX: 10,
              offsetY: 15,
              fill: new Fill({
                  color: "rgb(230, 165, 53)",
              }),
          }),
      }),
      tyCircleStyle12: new Style({
          fill: new Fill({
              color: "rgb(230, 165, 53)",
          }),
          stroke: new Stroke({
              color: "rgb(230, 165, 53)",
              width: 1,
          }),
          text: new Text({
              font: "bold 14px 微软雅黑",
              text: "十二级风圈",
              offsetX: 10,
              offsetY: 15,
              fill: new Fill({
                  color: "rgba(231,45,32,0.16)",
              }),
          }),
        })
      }
const props = defineProps({
  tybh: Array,
  AlertSignalLayer: Object,
  iswarn: String,
  data1: Boolean,
  data2: Boolean,
  data4: Boolean,
  data5: Boolean,
  data6: Boolean,
  warningRef: Object,
  networkMode: String,
})
const emit = defineEmits(["update:data1", "update:data2", "update:data4","update:data5","update:data6", "networkPointSelected", "routeResultReady"])
const tftrack = ref(null)
const gettrackData = async () => {
  const response = await fetch('http://127.0.0.1:5000/typhoon_track/202501')
  const data = await response.json()
  if (data.code === 200)
   tftrack.value = data.data
  console.log(tftrack.value[0])
}
const initmap1 = new TileLayer({
      source: new XYZ({url:basemap1}),
      visible: true
    })
const initmap2 = new TileLayer({
      source: new XYZ({url:basemap2}),
      visible: false
    })
const initMap = () => {
  map = new Map({
  target: 'map',
  layers: [initmap1,initmap2,measureLayer,queryLayer,networkLayer,routeVectorLayer,rescueLayer],
  view: new View({
    center: [110.33119, 20.031971],
    zoom: 8,
    projection: 'EPSG:4326'
  }),
  controls: defaultControls().extend([
        new FullScreen()
    ])
  })
const overviewMap = new OverviewMap({
  collapsed: false,
  wrapX: false,
  layers:[
    new TileLayer({
            source:new XYZ({url:basemap1})
          })
        ],
})
map.addControl(overviewMap)
const popuptyphoon = new Overlay({
    element: document.getElementById('popuptyphoon'),
    autoPan: true,
    autoPanAnimation: { duration: 250 },
    positioning: 'bottom-center',
    offset: [0, -15]
  })
map.addOverlay(popuptyphoon)
const popupalertsignal = new Overlay({
    element: document.getElementById('popupalertsignal'),
    autoPan: true,
    autoPanAnimation: { duration: 250 },
    positioning: 'bottom-center',
    offset: [0, -15]
  })
map.addOverlay(popupalertsignal)
map.on('pointermove', (e)=>{
  let coordinate = e.coordinate
  let hovered = false
  map.forEachFeatureAtPixel(e.pixel, (feature,layer)=> {
    if (layer && layer.get('name') === 'typhoonlayer'&& feature.getGeometry().getType() === 'Point') {
      const pt = feature.get('轨迹点')
      const tybh = feature.get('编号')
      if (!pt) return
      const levelClass = getTyphoonLevelClass(pt.typhoon_level)
      const html = `
        <div class="popup-title">🌀 ${pt.zh_name || ''} <small style="color:#999">${pt.en_name || ''}</small></div>
        <div class="popup-row"><span class="popup-label">编号</span><span class="popup-value">${tybh || '-'}</span></div>
        <div class="popup-row"><span class="popup-label">坐标</span><span class="popup-value">${pt.lon}, ${pt.lat}</span></div>
        <div class="popup-row"><span class="popup-label">风速</span><span class="popup-value">${pt.wind_speed || '-'} m/s</span></div>
        <div class="popup-row"><span class="popup-label">气压</span><span class="popup-value">${pt.pressure || '-'} hPa</span></div>
        <div class="popup-row"><span class="popup-label">等级</span><span class="popup-value"><span class="popup-level ${levelClass}">${pt.typhoon_level || '-'}</span></span></div>
        <div class="popup-row"><span class="popup-label">时间</span><span class="popup-value">${pt.curren_time || '-'}</span></div>
      `
      document.getElementById('popuptyphoon').innerHTML = html
      popuptyphoon.setPosition(coordinate);
      hovered = true
    }
    if (layer && layer.get('name') === 'AlertSignalLayer'){
      const features = feature.get('features');
      if (features && features.length === 1) {
        const f = features[0];
        const title = f.get('title') || ''
        const headline = f.get('headline') || ''
        const effective = f.get('effective') || ''
        const desc = f.get('description') || ''
        const levelText = extractPopupLevel(headline)
        const levelClass = 'popup-level-' + (levelText === '红色' ? 'red' : levelText === '橙色' ? 'orange' : levelText === '黄色' ? 'yellow' : 'blue')
        const typeMatch = title.match(/发布(.+?)(?:蓝色|黄色|橙色|红色)/)
        const warnType = typeMatch ? typeMatch[1] : ''
        const province = extractProvince(title)
        const shortDesc = desc.length > 80 ? desc.substring(0, 80) + '...' : desc
        const html = `
          <div class="popup-title">⚠ ${warnType || '预警'}${levelText ? ' <span class="popup-level ' + levelClass + '">' + levelText + '</span>' : ''}</div>
          ${province ? '<div class="popup-row"><span class="popup-label">地区</span><span class="popup-value">' + province + '</span></div>' : ''}
          ${effective ? '<div class="popup-row"><span class="popup-label">时间</span><span class="popup-value">' + effective + '</span></div>' : ''}
          ${shortDesc ? '<div class="popup-desc">' + shortDesc + '</div>' : ''}
        `
        document.getElementById('popupalertsignal').innerHTML = html
        popupalertsignal.setPosition(coordinate);
        hovered = true;
      } else if (features && features.length > 1) {
        const html = `<div class="popup-title">⚠ 该区域有 ${features.length} 个预警信号</div>`
        document.getElementById('popupalertsignal').innerHTML = html
        popupalertsignal.setPosition(coordinate);
        hovered = true;
      }
    }
  })
  if (!hovered) { 
      popuptyphoon.setPosition(undefined)
      popupalertsignal.setPosition(undefined)
  }
})
  DrawStromAlertLineLayer24()
  DrawStromAlertLineLayer48()
}
const addDrawInteraction1 = (type) => { 
  drawInteraction1 = new Draw({
    source: measureSource,
    type: type,
  })
  drawInteraction1.on('drawstart', () => {
    console.log('drawstart事件触发')
  })
  drawInteraction1.on('drawend', (e) => {
    const feature = e.feature
    const Geometry = feature.getGeometry()
    const length = getLength(Geometry,{projection: 'EPSG:4326'})/1000
    const lengthkm = length.toFixed(2)
    feature.setStyle(lineStyle(lengthkm));
  })
  map.addInteraction(drawInteraction1)
}
const addDrawInteraction2 = (type) => { 
  drawInteraction2 = new Draw({
    source: measureSource,
    type: type,
  })
  drawInteraction2.on('drawstart', () => {
    console.log('drawstart事件触发')
  })
  drawInteraction2.on('drawend', (e) => {
    const feature = e.feature
    const Geometry = feature.getGeometry()
    const center = Geometry.getInteriorPoint()
    const area = getArea(Geometry,{projection: 'EPSG:4326'})/1000000
    const areakm = area.toFixed(2)
    feature.setStyle(new Style({
        fill: new Fill({
            color: 'rgba(255, 0, 0, 0.1)'
        }),
        stroke: new Stroke({
            color: '#ff0000',
            width: 2
        }),
        text: new Text({
            text: `总面积${areakm}km²`,
            font: '18px Arial',
            stroke: new Stroke({ 
                color: '#ffffff',
                width: 3
            }),
            textAlign: 'center',
            fill: new Fill({
                color: '#000'
            }),
            textBaseline: 'middle',
            offsetY: -35,
            offsetX: 0
        })
    }))
    console.log('面积量算结果是'+areakm+'平方公里')
})
  map.addInteraction(drawInteraction2)
}
const lineStyle = (num)=>{ 
  let style = new Style({
     stroke: new Stroke({
        color: '#ff6600',
        width: 3,
        lineDash: [5, 5]}),
      fill: new Fill({
        color: 'rgba(0, 255, 0, 0.1)'}),
      image: new Circle({
        radius: 5,
        fill: new Fill({
          color: '#ff6600'})}),
      text: new Text({
          text: `总长度${num} km`,
          font: '14px Arial',
          fill: new Fill({
              color: '#ff0000'
          }),
          stroke: new Stroke({
              color: '#ffffff',
              width: 3
          }),
          textAlign: 'center',
          textBaseline: 'bottom',  
          offsetX: 0,
          offsetY: -10             
      })
})
  return style
}
const DrawStromAlertLineLayer24 = () => {
const alertLine24 = [[127, 34], [127, 22], [119, 18], [113, 4.5], [105, 0]];
const featureLine24 = new Feature({
    name: '24小时警戒线',
    geometry: new LineString(alertLine24),
});
const vectorLine24 = new VectorSource({});
vectorLine24.addFeature(featureLine24);
const stromAlertLineLayer24 = new VectorLayer({
    source: vectorLine24,
    style: new Style({
        fill: new Fill({ color: [237, 41, 51], weight: 4 }),
        stroke: new Stroke({ color: [237, 41, 51], width: 2 }),
        text: new Text({
            font: 'Italic bold 12px 思源黑体',
            text: '24 小 时 警 戒 线',
            fill: new Fill({
                color: [237, 41, 51],
            }),
            placement: 'line',
            textAlign: 'left',
            textBaseline: 'bottom',
            rotateWithView: true,
            rotation: 90,
        }),
    }),
});
map.addLayer(stromAlertLineLayer24);
}
const DrawStromAlertLineLayer48 = ()=> {
const alertLine48 = [[132, 34], [132, 15], [120, 0], [105, 0]];
const featureLine48 = new Feature({
    name: '48小时警戒线',
    geometry: new LineString(alertLine48),
});
const vectorLine48 = new VectorSource({});
vectorLine48.addFeature(featureLine48);
const stromAlertLineLayer48 = new VectorLayer({
    source: vectorLine48,
    style: new Style({
        fill: new Fill({ color: 'blue', weight: 4 }),
        stroke: new Stroke({ color: 'blue', width: 2, lineDash: [6, 6] }),
        text: new Text({
            font: 'Italic bold 12px 思源黑体',
            text: '48 小 时 警 戒 线',
            fill: new Fill({
                color: 'blue',
            }),
            placement: 'line',
            textAlign: 'left',
            textBaseline: 'bottom',
            rotateWithView: true,
            rotation: 90,
        }),
    }),
});
map.addLayer(stromAlertLineLayer48);
}
const createTyphoonLayer = (tybh)=> {
  const source = new VectorSource();
  const layer = new VectorLayer({
    id: `typhoon_${tybh}`,
    name: 'typhoonlayer',
    source: source,
    style: new Style({
      stroke: new Stroke({ color: 'red', width: 2 })
    }),
    updateWhileAnimating: true,
    updateWhileInteracting: true
  });
  map.addLayer(layer);
  typhoonLayers[tybh] = layer;
  return {layer:layer,source:source};
}
function judgeColorByWindLevel(typhoon_level) {
  const mapObj = {
    '6级': "#02ff02",
    '7级':"#02ff02",
    '8级': "#0264ff",
    '9级': "#0264ff",
    '10级': "#fffb05",
    '11级': "#fffb05",
    '12级': "#ffac05",
    '13级': "#ffac05",
    '14级': "#f00f00",
    '15级': "#f00f00",
    '16级': "#b10021",
    "17级以上": "#b10021"
  };
  return mapObj[typhoon_level];
}
const drawTyphoonTrack = async (tybh) => {
  const response = await fetch(`http://127.0.0.1:5000/typhoon_track/${tybh}`)
  const data = await response.json()
  if (data.code !== 200) return

  let index = 0 
  const {layer,source} = createTyphoonLayer(tybh)
  let lastPoint= null
  let lastcircle = null
  // const st = [data.data[0].lon,data.data[0].lat]
  // const en = [data.data[data.data.length - 1].lon, data.data[data.data.length - 1].lat]
  timer = setInterval(() => {
  if (index >= data.data.length) {
    clearInterval(timer);
    return;
  }
  const pointItem = data.data[index]
  const position = [pointItem.lon, pointItem.lat]
  const redius = [pointItem.redius_7_nw,pointItem.redius_7_sw,pointItem.redius_7_se,pointItem.redius_7_ne]
  const lastPointItem = index > 0 ? data.data[index - 1] : null
  const lastPointPosition = lastPointItem ? [lastPointItem.lon, lastPointItem.lat] : null
if (lastPoint) {
  lastPoint.setStyle(style(lastPointItem.typhoon_level))
}
if (lastcircle) {
  source.removeFeature(lastcircle.nw)
  source.removeFeature(lastcircle.sw)
  source.removeFeature(lastcircle.se)
  source.removeFeature(lastcircle.ne)
}
  const feature = new Feature({
    geometry: new Point(position),
  })
  feature.setStyle(flagStyle)
  feature.setId(`${tybh}_${index}`);
  feature.set('编号',tybh)
  feature.set('轨迹点', pointItem)
  lastPoint = feature
  source.addFeature(feature)
  const circlefeature = {
    nw:drawTyphoonCircle(position,redius[0],0,90),
    sw:drawTyphoonCircle(position,redius[1],90,180),
    se:drawTyphoonCircle(position,redius[2],180,270),
    ne:drawTyphoonCircle(position,redius[3],270,360)
  }
  lastcircle = circlefeature
  if(circlefeature.nw){
  source.addFeature(circlefeature.nw)
  }
  if(circlefeature.sw){
  source.addFeature(circlefeature.sw)
  }
  if(circlefeature.se){
  source.addFeature(circlefeature.se)
  }
  if(circlefeature.ne){
  source.addFeature(circlefeature.ne)
  }
  if (index > 0) {
    const lineFeature = new Feature({
      geometry: new LineString([lastPointPosition, position]),
    });
    lineFeature.setStyle(
      new Style({
        stroke: new Stroke({
          color: "#595959",
        }),
      })
    );
    lineFeature.set('编号',tybh)
    source.addFeature(lineFeature);
  }
  map.getView().animate({
        center: position,
        duration: 10,  
        zoom: 5
    });
  index++
},50)
}
const drawTyphoonCircle =  (position,redius,start,end) => {
  if (!redius) {
    return null
  }
const radiusMeters = redius*1000        
const startAngleDeg = start              
const endAngleDeg = end           
const center3857 = fromLonLat(position)
const coordinates = []
const segments = 64
coordinates.push(center3857)
for (let i = 0; i <= segments; i++) {
    const fraction = i / segments;
    const angleDeg = startAngleDeg + (endAngleDeg - startAngleDeg) * fraction;
    const angleRad = angleDeg * Math.PI / 180;
    const dx = radiusMeters * Math.sin(angleRad);
    const dy = radiusMeters * Math.cos(angleRad);
    coordinates.push([center3857[0] + dx, center3857[1] + dy]);
}
 if (coordinates.length > 0) {
    coordinates.push(coordinates[0])
  }
  const polygon3857 = new Polygon([coordinates]);
  const polygon4326 = polygon3857.clone().transform('EPSG:3857', 'EPSG:4326')
const feature = new Feature({
  geometry:polygon4326,
})
feature.setStyle(tyCircleStyles.tyCircleStyle7)
return feature
}
const UnTyphoonTrack = (tybh) => {
  const layer = typhoonLayers[tybh];
  if (layer) {
    map.removeLayer(layer);
    delete typhoonLayers[tybh];
  }
}
watch(
  () => props.tybh,
  (newValStr, oldValStr) => {
    const added = newValStr.filter(tybh => !oldValStr.includes(tybh))
    const removed = oldValStr.filter(tybh => !newValStr.includes(tybh))
    
    added.forEach(tybh => {
      if (!animatedSet.value.has(tybh)) {
        drawTyphoonTrack(tybh)
        animatedSet.value.add(tybh)
      }
    })
    
    removed.forEach(tybh => {
      if (animatedSet.value.has(tybh)) {
        UnTyphoonTrack(tybh)
        animatedSet.value.delete(tybh)
      }
    })
  },
  { deep: true }
)
// 监听 AlertSignalLayer 变化，一旦可用就加入地图（解决初始化时序问题）
watch(
  () => props.AlertSignalLayer,
  (layer) => {
    if (map && layer && !addlayer) {
      map.addLayer(layer)
      addlayer = true
    }
  }
)

watch(
  () => props.iswarn,
  (newaside) => {
    if (!map) return
    if (newaside==='typhoon-warning') {
      queryLayer.setVisible(true)
      // 恢复之前的查询模式
      if (currentQueryMode) {
        setQueryMode(currentQueryMode)
      }
    } else {
      if (props.AlertSignalLayer) props.AlertSignalLayer.setVisible(false)
      queryLayer.setVisible(false)
      // 移除绘制交互，但保留 currentQueryMode 以便切回时恢复
      if (drawQuery && map) {
        map.removeInteraction(drawQuery)
        drawQuery = null
      }
      if (pointHandlerBound && map) {
        map.un('singleclick', handlePointClick)
        pointHandlerBound = false
      }
    }
  }
)

const setTyphoonWarningRef = (ref) => {
  typhoonWarningRef = ref
}

const setQueryMode = (mode) => {
  currentQueryMode = mode
  if (!map) {
    return
  }
  // 清除旧的绘制交互
  if (drawQuery) {
    map.removeInteraction(drawQuery)
    drawQuery = null
  }
  // 取消点选监听，防止重复绑定
  if (pointHandlerBound) {
    map.un('singleclick', handlePointClick)
    pointHandlerBound = false
  }
  if (drawInteraction1) map.removeInteraction(drawInteraction1)
  if (drawInteraction2) map.removeInteraction(drawInteraction2)
  // 显示查询图层
  queryLayer.setVisible(true)

  if (mode === 'point') {
    map.on('singleclick', handlePointClick)
    pointHandlerBound = true
  } else if (mode === 'box') {
    drawQuery = new Draw({
      source: querySource,
      type: 'Circle',
      geometryFunction: function(coordinates, geometry) {
        if (!geometry) {
          geometry = new Polygon([])
        }
        // Circle Draw 类型传入的 coordinates 为 [center, corner]
        const center = coordinates[0]
        const corner = coordinates[1]
        const dx = corner[0] - center[0]
        const dy = corner[1] - center[1]
        geometry.setCoordinates([[
          [center[0] - dx, center[1] - dy],
          [center[0] + dx, center[1] - dy],
          [center[0] + dx, center[1] + dy],
          [center[0] - dx, center[1] + dy],
          [center[0] - dx, center[1] - dy]
        ]])
        return geometry
      }
    })
    drawQuery.on('drawend', handleDrawEnd)
    map.addInteraction(drawQuery)
  } else if (mode === 'circle') {
    drawQuery = new Draw({
      source: querySource,
      type: 'Circle'
    })
    drawQuery.on('drawend', handleDrawEnd)
    map.addInteraction(drawQuery)
  }
}

const handlePointClick = (event) => {
  if (currentQueryMode !== 'point' || !map) return
  querySource.clear()

  const coordinate = event.coordinate
  const pointFeature = new Feature({ geometry: new Point(coordinate) })
  pointFeature.setStyle(new Style({
    image: new Circle({ radius: 8, fill: new Fill({ color: '#ff0000' }), stroke: new Stroke({ color: '#fff', width: 2 }) })
  }))
  querySource.addFeature(pointFeature)

  const warningInstance = getWarningInstance()
  if (warningInstance && warningInstance.queryByPoint) {
    warningInstance.queryByPoint(coordinate, 1.0)
  }
}

const handleDrawEnd = (event) => {
  const feature = event.feature
  const geometry = feature.getGeometry()
  // 清除旧的查询图形，只保留最新绘制的
  querySource.clear()
  // querySource.addFeature(feature)

  const warningInstance = getWarningInstance()
  if (!warningInstance) return

  if (currentQueryMode === 'box' && geometry.getType() === 'Polygon') {
    const extent = geometry.getExtent()
    if (warningInstance.queryByBox) {
      warningInstance.queryByBox(extent)
    }
  } else if (currentQueryMode === 'circle' && geometry.getType() === 'Circle') {
    const center = geometry.getCenter()
    const radius = geometry.getRadius()
    if (warningInstance.queryByCircle) {
      warningInstance.queryByCircle(center, radius)
    }
  }
}

const clearQuery = () => {
  if (drawQuery && map) {
    map.removeInteraction(drawQuery)
    drawQuery = null
  }
  if (pointHandlerBound && map) {
    map.un('singleclick', handlePointClick)
    pointHandlerBound = false
  }
  querySource.clear()
  queryLayer.setVisible(false)
  if (props.AlertSignalLayer) {
    props.AlertSignalLayer.setVisible(false)
  }
  currentQueryMode = null
}

// ===== 网络分析功能 =====
let networkPickTarget = null // 'start' | 'end' | 'disaster' | null
let networkClickBound = false

let routePointCount = 0 // 当前已添加的路径点数量

const handleNetworkClick = (event) => {
  if (!networkPickTarget || !map) return
  const coordinate = event.coordinate

  // 受灾点选取（救援分析模式）
  if (networkPickTarget === 'disaster') {
    const disasterMarker = new Feature({ geometry: new Point(coordinate) })
    disasterMarker.setStyle(new Style({
      image: new Circle({ radius: 10, fill: new Fill({ color: '#ff4444' }), stroke: new Stroke({ color: '#fff', width: 2 }) }),
      text: new Text({ text: '灾', fill: new Fill({ color: '#fff' }), font: 'bold 10px sans-serif', textAlign: 'center', textBaseline: 'middle' })
    }))
    disasterMarker.set('_network_type', 'disaster')
    networkSource.addFeature(disasterMarker)
    emit('networkPointSelected', { type: 'disaster', coordinate })
    stopNetworkPick()
    return
  }

  // 多点路径规划模式：每次点击添加一个途经点
  if (networkPickTarget === 'addRoutePoint' && currentNetworkMode === 'route') {
    routePointCount++
    const marker = new Feature({ geometry: new Point(coordinate) })
    // 更新所有已有标记的序号（因为中间点可能是起点/终点）
    const existingRoutePoints = networkSource.getFeatures().filter(f => f.get('_network_type') === 'routePoint')
    // 当前点是第 routePointCount 个
    const idx = routePointCount
    // 起点绿色，中间点蓝色，终点暂时不确定（最后一个点在计算时确定）
    const isFirst = idx === 1
    const color = isFirst ? '#67c23a' : '#409eff'
    const label = isFirst ? '起' : String(idx)

    marker.setStyle(new Style({
      image: new Circle({ radius: 8, fill: new Fill({ color }), stroke: new Stroke({ color: '#fff', width: 2 }) }),
      text: new Text({ text: label, fill: new Fill({ color: '#fff' }), font: 'bold 10px sans-serif', textAlign: 'center', textBaseline: 'middle' })
    }))
    marker.set('_network_type', 'routePoint')
    marker.set('_route_index', idx)
    networkSource.addFeature(marker)

    // 更新所有标记的样式（最后一个添加的点显示为"终"）
    const allRoutePoints = networkSource.getFeatures().filter(f => f.get('_network_type') === 'routePoint')
    allRoutePoints.forEach((f, i) => {
      const total = allRoutePoints.length
      const fIdx = f.get('_route_index')
      let c, lbl
      if (i === 0) { c = '#67c23a'; lbl = '起' }
      else if (i === total - 1 && total > 1) { c = '#f56c6c'; lbl = '终' }
      else { c = '#409eff'; lbl = String(i + 1) }
      f.setStyle(new Style({
        image: new Circle({ radius: 8, fill: new Fill({ color: c }), stroke: new Stroke({ color: '#fff', width: 2 }) }),
        text: new Text({ text: lbl, fill: new Fill({ color: '#fff' }), font: 'bold 10px sans-serif', textAlign: 'center', textBaseline: 'middle' })
      }))
    })

    emit('networkPointSelected', { type: 'routePoint', coordinate })
    // 不自动停止选取，允许连续添加多个点
  }
}

// 开始选取模式：绑定点击事件，仅在用户点击"选取"按钮时调用
const startNetworkPick = (target) => {
  stopNetworkPick() // 先清理旧的绑定
  networkPickTarget = target
  // 根据选取目标自动恢复网络分析模式
  if (target === 'addRoutePoint') currentNetworkMode = 'route'
  else if (target === 'disaster') currentNetworkMode = 'rescue'
  if (map && !networkClickBound) {
    map.on('singleclick', handleNetworkClick)
    networkClickBound = true
  }
}

// 停止选取模式：解绑点击事件
const stopNetworkPick = () => {
  if (networkClickBound && map) {
    map.un('singleclick', handleNetworkClick)
    networkClickBound = false
  }
  networkPickTarget = null
}

const setNetworkMode = (mode) => {
  currentNetworkMode = mode
  if (!map) return
  // 清除之前的网络分析结果和点击绑定
  stopNetworkPick()
  networkSource.clear()
  clearRescueAnalysis()
  if (mode) {
    networkLayer.setVisible(true)
  } else {
    networkLayer.setVisible(false)
  }
}

const clearAnalysis = () => {
  stopNetworkPick()
  networkSource.clear()
  routeSource.clear()
  clearRescueAnalysis()
  currentNetworkMode = null
  routePointCount = 0
  // 不隐藏图层，确保下次路径规划可正常使用
}

// ===== 救援分析渲染 =====
const showRescueAnalysis = (data) => {
  clearRescueAnalysis()

  const geojsonFormat = new GeoJSON()
  const newFeatures = []

  // 1. 安全区域 - 绿色面
  if (data.safe_zone_geojson) {
    try {
      const safeFeature = geojsonFormat.readFeature({
        type: 'Feature',
        geometry: data.safe_zone_geojson,
        properties: {}
      })
      safeFeature.setStyle(new Style({
        fill: new Fill({ color: 'rgba(0, 200, 0, 0.2)' }),
        stroke: new Stroke({ color: '#00c800', width: 2, lineDash: [6, 4] })
      }))
      newFeatures.push(safeFeature)
    } catch (e) { console.warn('解析安全区GeoJSON失败:', e) }
  }

  // 2. 风险区域 - 红色面
  if (data.risk_zones_geojson) {
    try {
      const riskFeature = geojsonFormat.readFeature({
        type: 'Feature',
        geometry: data.risk_zones_geojson,
        properties: {}
      })
      riskFeature.setStyle(new Style({
        fill: new Fill({ color: 'rgba(255, 0, 0, 0.25)' }),
        stroke: new Stroke({ color: '#ff0000', width: 2 })
      }))
      newFeatures.push(riskFeature)
    } catch (e) { console.warn('解析风险区GeoJSON失败:', e) }
  }

  // 3. 医院覆盖区 - 蓝色面
  if (data.hospital_coverages && data.hospital_coverages.length > 0) {
    data.hospital_coverages.forEach(hc => {
      try {
        const covFeature = geojsonFormat.readFeature({
          type: 'Feature',
          geometry: hc.geojson,
          properties: { name: hc.name }
        })
        covFeature.setStyle(new Style({
          fill: new Fill({ color: 'rgba(0, 100, 255, 0.15)' }),
          stroke: new Stroke({ color: '#0064ff', width: 1.5, lineDash: [4, 4] })
        }))
        newFeatures.push(covFeature)
      } catch (e) { console.warn('解析医院覆盖区GeoJSON失败:', e) }
    })
  }

  // 4. 受灾点 - 红色标记
  if (data.disaster_point) {
    const dp = data.disaster_point
    const dpMarker = new Feature({ geometry: new Point([dp.longitude, dp.latitude]) })
    dpMarker.setStyle(new Style({
      image: new Circle({ radius: 12, fill: new Fill({ color: '#ff0000' }), stroke: new Stroke({ color: '#fff', width: 3 }) }),
      text: new Text({ text: '灾', fill: new Fill({ color: '#fff' }), font: 'bold 12px sans-serif', textAlign: 'center', textBaseline: 'middle' })
    }))
    newFeatures.push(dpMarker)
  }

  // 5. 可到达医院 - 蓝色标记
  if (data.safe_hospitals && data.safe_hospitals.length > 0) {
    data.safe_hospitals.forEach(h => {
      const hMarker = new Feature({ geometry: new Point([h.longitude, h.latitude]) })
      hMarker.setStyle(new Style({
        image: new Circle({ radius: 8, fill: new Fill({ color: '#0066ff' }), stroke: new Stroke({ color: '#fff', width: 2 }) }),
        text: new Text({
          text: h.name,
          fill: new Fill({ color: '#0066ff' }),
          font: '11px sans-serif',
          offsetY: -16,
          stroke: new Stroke({ color: '#fff', width: 3 })
        })
      }))
      newFeatures.push(hMarker)
    })
  }

  rescueSource.addFeatures(newFeatures)
  rescueLayer.setVisible(true)

}

const clearRescueAnalysis = () => {
  rescueSource.clear()
  rescueLayer.setVisible(false)
}

const updateMultiRouteWms = async (params) => {
  routeSource.clear()
  const points = params.points // [[lon, lat], ...]
  if (!points || points.length < 2) return

  try {
    let totalDistanceKm = 0
    let totalSegments = 0
    const allFeatures = []

    // 逐段计算最短路径
    for (let i = 0; i < points.length - 1; i++) {
      const [startLon, startLat] = points[i]
      const [endLon, endLat] = points[i + 1]
      const url = `/flask/shortest_path?start_lon=${startLon}&start_lat=${startLat}&end_lon=${endLon}&end_lat=${endLat}`

      const response = await fetch(url)
      const result = await response.json()

      if (result.code !== 200 || !result.data || !result.data.geojson) {
        emit('routeResultReady', { error: `第${i + 1}段路径计算失败：${result.error || '未找到有效路径'}` })
        return
      }

      const data = result.data
      const routeFeature = new GeoJSON().readFeature({
        type: 'Feature',
        geometry: data.geojson,
        properties: {}
      })
      allFeatures.push(routeFeature)
      totalDistanceKm += data.total_distance_km || 0
      totalSegments += data.segment_count || 0
    }

    // 添加所有路径段到图层
    routeSource.addFeatures(allFeatures)
    routeVectorLayer.setVisible(true)

    // 缩放到路径范围
    const extent = routeSource.getExtent()
    map.getView().fit(extent, { padding: [80, 80, 80, 80], duration: 500 })

    // 通知 PathPlanning 组件路径结果
    emit('routeResultReady', {
      total_distance_km: totalDistanceKm,
      segment_count: totalSegments
    })
  } catch (e) {
    console.error('获取最短路径失败:', e)
    emit('routeResultReady', { error: '路径计算失败，请稍后重试' })
  }
}

// 监听 networkMode 变化（控制网络分析功能的启用/禁用）
watch(
  () => props.networkMode,
  (mode) => {
    if (!map) return
    if (mode) {
      // 网络分析面板激活，显示图层并等待 NetworkAnalysis 组件设置具体模式
      networkLayer.setVisible(true)
    } else {
      // 网络分析面板关闭，清除分析结果
      clearAnalysis()
    }
  }
)

// ===== 台风缓冲区分析 =====
let bufferSource = new VectorSource({})
let bufferLayer = new VectorLayer({
  source: bufferSource,
  zIndex: 12,
  style: new Style({
    stroke: new Stroke({ color: 'rgba(255, 165, 0, 0.8)', width: 2 }),
    fill: new Fill({ color: 'rgba(255, 165, 0, 0.15)' })
  })
})

// 在 initMap 之后添加 bufferLayer
const addBufferLayer = () => {
  if (map && !map.getLayers().getArray().includes(bufferLayer)) {
    map.addLayer(bufferLayer)
  }
}

const showTyphoonBuffer = async (tybh) => {
  if (!tybh || !map) return
  clearTyphoonBuffer()
  addBufferLayer()
  
  try {
    const response = await fetch(`http://127.0.0.1:5000/typhoon_track/${tybh}`)
    const result = await response.json()
    if (result.code !== 200 || !result.data || result.data.length === 0) return
    
    const track = result.data
    // 取最新一个轨迹点的风圈数据
    const latest = track[track.length - 1]
    const position = [latest.lon, latest.lat]
    
    // 绘制七级风圈（如果有数据）
    const radius_7 = [latest.redius_7_ne, latest.redius_7_se, latest.redius_7_sw, latest.redius_7_nw]
    if (radius_7.some(r => r)) {
      const bufferFeature = drawBufferCircle(position, radius_7, '七级风圈')
      if (bufferFeature) bufferSource.addFeature(bufferFeature)
    }
    
    // 在中心点添加标记
    const centerMarker = new Feature({ geometry: new Point(position) })
    centerMarker.setStyle(new Style({
      image: new Circle({ radius: 10, fill: new Fill({ color: '#ff6600' }), stroke: new Stroke({ color: '#fff', width: 2 }) }),
      text: new Text({ text: latest.zh_name || '台风', fill: new Fill({ color: '#333' }), font: 'bold 12px sans-serif', offsetY: -20 })
    }))
    bufferSource.addFeature(centerMarker)
    
    bufferLayer.setVisible(true)
    
    // 缩放至缓冲区范围
    if (bufferSource.getFeatures().length > 0) {
      const extent = bufferSource.getExtent()
      map.getView().fit(extent, { padding: [50, 50, 50, 50], duration: 500 })
    }
  } catch (e) {
    console.warn('加载台风缓冲区失败:', e)
  }
}

const drawBufferCircle = (position, radiusArray, label) => {
  // radiusArray: [ne, se, sw, nw] 单位: km
  if (!radiusArray || !radiusArray.some(r => r)) return null
  
  const center3857 = fromLonLat(position)
  const coordinates = []
  const segments = 64
  
  // 按象限绘制不规则圆形
  for (let i = 0; i <= segments; i++) {
    const angleDeg = (360 / segments) * i
    const angleRad = angleDeg * Math.PI / 180
    
    // 根据角度确定所在象限的半径
    let radius
    if (angleDeg >= 0 && angleDeg < 90) {
      radius = (radiusArray[0] || radiusArray[1] || radiusArray[2] || radiusArray[3]) * 1000
    } else if (angleDeg >= 90 && angleDeg < 180) {
      radius = (radiusArray[1] || radiusArray[0] || radiusArray[2] || radiusArray[3]) * 1000
    } else if (angleDeg >= 180 && angleDeg < 270) {
      radius = (radiusArray[2] || radiusArray[3] || radiusArray[0] || radiusArray[1]) * 1000
    } else {
      radius = (radiusArray[3] || radiusArray[2] || radiusArray[1] || radiusArray[0]) * 1000
    }
    
    const dx = radius * Math.sin(angleRad)
    const dy = radius * Math.cos(angleRad)
    coordinates.push([center3857[0] + dx, center3857[1] + dy])
  }
  coordinates.push(coordinates[0]) // 闭合
  
  const polygon3857 = new Polygon([coordinates])
  const polygon4326 = polygon3857.clone().transform('EPSG:3857', 'EPSG:4326')
  
  const feature = new Feature({ geometry: polygon4326 })
  feature.setStyle(new Style({
    stroke: new Stroke({ color: 'rgba(255, 165, 0, 0.8)', width: 2 }),
    fill: new Fill({ color: 'rgba(255, 165, 0, 0.15)' }),
    text: new Text({
      text: label,
      fill: new Fill({ color: 'rgba(255, 165, 0)' }),
      font: 'bold 12px 微软雅黑',
      offsetY: 15
    })
  }))
  return feature
}

const clearTyphoonBuffer = () => {
  bufferSource.clear()
  bufferLayer.setVisible(false)
}
// 暴露给父组件app
defineExpose({
  setQueryMode,
  clearQuery,
  setTyphoonWarningRef,
  setNetworkMode,
  clearAnalysis,
  updateMultiRouteWms,
  startNetworkPick,
  stopNetworkPick,
  showTyphoonBuffer,
  clearTyphoonBuffer,
  showRescueAnalysis,
  clearRescueAnalysis
})

watch(()=>props.data1, (newVal, oldVal) => {
  if (newVal) {
    if(drawInteraction2) map.removeInteraction(drawInteraction2)
    emit('update:data2', false)
    addDrawInteraction1('LineString')
  } else {
    emit('update:data1', false)
    map.removeInteraction(drawInteraction1)
}})
watch(()=>props.data2, (newVal, oldVal) => {
  if (newVal) {
    if(drawInteraction1) map.removeInteraction(drawInteraction1)
    emit('update:data1', false)
    addDrawInteraction2('Polygon')
  } else {
    emit('update:data2', false)
    map.removeInteraction(drawInteraction2)
}})
watch(()=>props.data4, (newVal, oldVal) => {
    measureSource.clear()
    emit('update:data1', false)
    emit('update:data2', false)
    map.removeInteraction(drawInteraction2)
    map.removeInteraction(drawInteraction1)
})
watch(()=>props.data5, (newVal, oldVal) => {
    if(newVal) {
      initmap2.setVisible(true)
      emit('update:data6', false)
      initmap1.setVisible(false)
    } else {
      initmap2.setVisible(false)
      emit('update:data6', true)
      initmap1.setVisible(true)
    }
})
watch(()=>props.data6, (newVal, oldVal) => {
    if(newVal) {
      initmap1.setVisible(true)
      emit('update:data5', false)
      initmap2.setVisible(false)
    } else {
      initmap1.setVisible(false)
      emit('update:data5', true)
      initmap2.setVisible(true)
    }
})

onMounted(() => {
  initMap();
  // 如果已经有待处理的查询模式，重新设置
  if (currentQueryMode && setQueryMode) {
    setQueryMode(currentQueryMode)
  }
})
</script>

<style scoped>
  .basemap-container {
    width: 100%;
    height: 100%;
    position: relative;
  }
  #map {
    width: 100%;
    height: 100%;
  }
  #popupalertsignal {
    position: absolute;
    z-index: 1000;
  }
  #popuptyphoon {
    position: absolute;
    z-index: 1000;
  }
</style>

<style>
/* 弹窗卡片基础样式（非 scoped，因为 Overlay 渲染在组件外部） */
.popup-card {
  background: #fff;
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  box-shadow: 0 4px 16px rgba(0,0,0,0.12);
  padding: 12px 16px;
  min-width: 200px;
  max-width: 320px;
  font-size: 13px;
  color: #333;
  line-height: 1.6;
  pointer-events: auto;
}
.popup-card .popup-title {
  font-size: 14px;
  font-weight: bold;
  margin-bottom: 6px;
  color: #222;
  border-bottom: 1px solid #eee;
  padding-bottom: 6px;
}
.popup-card .popup-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}
.popup-card .popup-label {
  color: #888;
  flex-shrink: 0;
}
.popup-card .popup-value {
  color: #333;
  font-weight: 500;
  text-align: right;
}
.popup-card .popup-desc {
  margin-top: 6px;
  font-size: 12px;
  color: #666;
  line-height: 1.5;
  max-height: 60px;
  overflow: hidden;
  text-overflow: ellipsis;
}
.popup-typhoon .popup-title {
  color: #d4380d;
}
.popup-alert .popup-title {
  color: #cf1322;
}
.popup-card .popup-level {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 3px;
  font-size: 12px;
  font-weight: bold;
  color: #fff;
}
.popup-card .popup-level-red { background: #f5222d; }
.popup-card .popup-level-orange { background: #fa8c16; }
.popup-card .popup-level-yellow { background: #fadb14; color: #333; }
.popup-card .popup-level-blue { background: #1890ff; }
</style>
