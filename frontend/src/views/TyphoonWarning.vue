<template>
  <div class="TyphoonWarning">
    <!-- 查询模式切换 -->
    <el-radio-group v-model="searchType" size="small" style="margin-bottom: 10px; width: 100%;">
      <el-radio-button value="spatial">空间查询</el-radio-button>
      <el-radio-button value="thematic">专题检索</el-radio-button>
    </el-radio-group>

    <!-- 空间查询面板 -->
    <div v-show="searchType === 'spatial'" class="query-panel">
      <el-radio-group v-model="queryMode" style="margin-bottom: 10px;">
        <el-radio-button value="point">点选查询</el-radio-button>
        <el-radio-button value="box">矩形查询</el-radio-button>
        <el-radio-button value="circle">圆形查询</el-radio-button>
      </el-radio-group>
    </div>

    <!-- 专题检索面板 -->
    <div v-show="searchType === 'thematic'" class="thematic-panel">
      <div class="filter-row">
        <el-select v-model="filterType" placeholder="预警类型" clearable size="small" style="width: 120px;">
          <el-option v-for="item in typeOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
        <el-select v-model="filterLevel" placeholder="预警等级" clearable size="small" style="width: 120px;">
          <el-option v-for="item in levelOptions" :key="item.value" :label="item.label" :value="item.value" />
        </el-select>
      </div>
      <div class="filter-row">
        <el-select v-model="filterProvince" placeholder="省份" clearable size="small" filterable style="width: 180px;">
          <el-option v-for="item in provinceOptions" :key="item" :label="item" :value="item" />
        </el-select>
        <el-input v-model="filterKeyword" placeholder="关键词搜索" clearable size="small" style="width: 160px;"
          @keyup.enter="thematicSearch" />
      </div>
      <div class="filter-row">
        <el-button type="primary" @click="thematicSearch" size="small">检索</el-button>
        <el-button @click="clearThematicSearch" size="small">重置</el-button>
      </div>
    </div>

    <!-- 操作栏 -->
    <div style="margin-bottom: 8px; display: flex; align-items: center; justify-content: space-between;">
      <el-button type="danger" @click="clearAll" size="small" plain>清除查询</el-button>
      <div style="font-size: 13px;">
        <span v-if="queryResults.length > 0" style="color: #409eff;">
          查询到 {{ queryResults.length }} 条预警信号
        </span>
        <span v-else-if="searchType === 'spatial'" style="color: #909399;">
          选择模式后在地图上操作
        </span>
        <span v-else style="color: #909399;">
          设置条件后点击检索
        </span>
      </div>
    </div>

    <!-- 结果表格 -->
    <el-table :data="paginatedResults" border stripe height="280" style="width: 100%" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="45" />
      <el-table-column prop="title" label="名称" show-overflow-tooltip min-width="160" />
      <el-table-column label="类型" width="80">
        <template #default="{ row }">{{ extractWarningType(row.title) }}</template>
      </el-table-column>
      <el-table-column label="等级" width="90">
        <template #default="{ row }">
          <el-tag :type="levelTagType(extractLevel(row.headline))" size="small">
            {{ extractLevel(row.headline) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="longitude" label="经度" width="75" />
      <el-table-column prop="latitude" label="纬度" width="75" />
    </el-table>

    <!-- 分页 -->
    <el-pagination
      v-model:current-page="currentPage"
      v-model:page-size="pageSize"
      :page-sizes="[10, 20, 50, 100]"
      :total="resultCount"
      layout="total, sizes, prev, pager, next"
      @size-change="handleSizeChange"
      @current-change="handleCurrentChange"
      style="margin-top: 8px; text-align: right;"
    />
  </div>
</template>

<script setup>
import VectorLayer from 'ol/layer/Vector'
import { Vector as VectorSource } from 'ol/source'
import { ref, watch, onMounted, defineEmits, computed } from 'vue'
import Feature from 'ol/Feature'
import Point from 'ol/geom/Point'
import { Style, Text, Fill, Stroke, Icon, Circle as CircleStyle } from 'ol/style'
import view_3248485 from '../data/view_3248485.json'
import { Cluster } from 'ol/source'

const WARNING_TYPES = ['台风','暴雨','暴雪','寒潮','大风','沙尘暴','高温','干旱','雷电','冰雹','霜冻','大雾','霾','道路结冰','森林火险','雷暴大风','强降雨']

const AlertSignalLayer = ref(null)
const emit = defineEmits(['layerEvent', 'setQueryMode', 'clearQuery'])
let clusterSource = ref(null)
let pointFeatures = ref([])
let allAlertData = ref([])

watch(AlertSignalLayer, () => {
  emit('layerEvent', AlertSignalLayer.value)
})

// ---- 查询模式 ----
const searchType = ref('spatial') // 'spatial' | 'thematic'
const queryMode = ref('')
const queryResults = ref([])
const currentPage = ref(1)
const pageSize = ref(10)

// ---- 专题检索筛选条件 ----
const filterType = ref('')
const filterLevel = ref('')
const filterProvince = ref('')
const filterKeyword = ref('')

// ---- 数据提取辅助函数 ----
const extractWarningType = (title) => {
  if (!title) return '未知'
  for (const type of WARNING_TYPES) {
    if (title.includes(type)) return type
  }
  return '其他'
}

const extractLevel = (headline) => {
  if (!headline) return ''
  const m = headline.match(/\[(.+?)\]/)
  if (!m) return ''
  const text = m[1]
  if (text.includes('特别严重') || text.includes('I级') || text.includes('Ⅰ级') || text.startsWith('I/')  || text.startsWith('Ⅰ/')) return '红色'
  if (text.includes('严重') || text.includes('II级') || text.includes('Ⅱ级') || text.startsWith('II/') || text.startsWith('Ⅱ/')) return '橙色'
  if (text.includes('较重') || text.includes('较大') || text.includes('III级') || text.includes('Ⅲ级') || text.startsWith('III') || text.startsWith('Ⅲ')) return '黄色'
  if (text.includes('一般') || text.includes('IV级') || text.includes('Ⅳ级') || text.startsWith('IV') || text.startsWith('Ⅳ')) return '蓝色'
  return ''
}

const extractProvince = (title) => {
  if (!title) return ''
  const m = title.match(/^(.+?(?:省|自治区|市))/)
  return m ? m[1] : ''
}

const levelTagType = (level) => {
  if (level === '红色') return 'danger'
  if (level === '橙色') return 'warning'
  if (level === '黄色') return 'warning'
  if (level === '蓝色') return 'info'
  return 'info'
}

// ---- 下拉选项 ----
const typeOptions = computed(() => {
  const types = new Set()
  allAlertData.value.forEach(item => {
    const t = extractWarningType(item.title)
    if (t && t !== '未知' && t !== '其他') types.add(t)
  })
  return [...types].sort().map(t => ({ label: t, value: t }))
})

const levelOptions = [
  { label: '红色 (I级/特别严重)', value: '红色' },
  { label: '橙色 (II级/严重)', value: '橙色' },
  { label: '黄色 (III级/较重)', value: '黄色' },
  { label: '蓝色 (IV级/一般)', value: '蓝色' },
]

const provinceOptions = computed(() => {
  const provinces = new Set()
  allAlertData.value.forEach(item => {
    const p = extractProvince(item.title)
    if (p) provinces.add(p)
  })
  return [...provinces].sort()
})

// ---- 分页与结果 ----
const resultCount = computed(() => {
  return queryResults.value.length > 0
    ? queryResults.value.length
    : (allAlertData.value ? allAlertData.value.length : 0)
})

const paginatedResults = computed(() => {
  const data = queryResults.value.length > 0 ? queryResults.value : allAlertData.value
  if (!data || data.length === 0) return []
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return data.slice(start, end)
})

// ---- 空间查询模式切换 ----
watch(queryMode, (newMode) => {
  emit('setQueryMode', newMode)
})

watch(searchType, (newType) => {
  if (newType === 'spatial') {
    // 切回空间查询时，恢复当前空间查询模式的交互
    emit('setQueryMode', queryMode.value)
  } else {
    // 切到专题检索时，移除地图绘制交互
    emit('clearQuery')
  }
})

// ---- 专题检索 ----
const thematicSearch = () => {
  queryResults.value = allAlertData.value.filter(item => {
    if (filterType.value) {
      if (extractWarningType(item.title) !== filterType.value) return false
    }
    if (filterLevel.value) {
      if (extractLevel(item.headline) !== filterLevel.value) return false
    }
    if (filterProvince.value) {
      if (!item.title || !item.title.includes(filterProvince.value)) return false
    }
    if (filterKeyword.value) {
      const kw = filterKeyword.value.toLowerCase()
      if (!item.title || !item.title.toLowerCase().includes(kw)) {
        if (!item.headline || !item.headline.toLowerCase().includes(kw)) {
          return false
        }
      }
    }
    return true
  })
  currentPage.value = 1
  updateLayerFeatures(queryResults.value)
}

const clearThematicSearch = () => {
  filterType.value = ''
  filterLevel.value = ''
  filterProvince.value = ''
  filterKeyword.value = ''
  queryResults.value = []
  currentPage.value = 1
  if (AlertSignalLayer.value) {
    AlertSignalLayer.value.setVisible(false)
    if (clusterSource) clusterSource.getSource().clear()
  }
}

// ---- 图层同步 ----
const updateLayerFeatures = (results) => {
  if (!clusterSource || !AlertSignalLayer.value) return
  const features = results
    .filter(item => item.longitude && item.latitude)
    .map(item => {
      const f = new Feature({ geometry: new Point([item.longitude, item.latitude]) })
      f.setProperties(item)
      return f
    })
  clusterSource.getSource().clear()
  clusterSource.getSource().addFeatures(features)
  AlertSignalLayer.value.setVisible(features.length > 0)
}

// ---- 分页事件 ----
const handleCurrentChange = (page) => { currentPage.value = page }
const handleSizeChange = (size) => { pageSize.value = size; currentPage.value = 1 }
const handleSelectionChange = (selection) => { console.log('选中的行:', selection) }

// ---- 清除所有查询 ----
const clearAll = () => {
  queryResults.value = []
  currentPage.value = 1
  filterType.value = ''
  filterLevel.value = ''
  filterProvince.value = ''
  filterKeyword.value = ''
  queryMode.value = ''
  if (AlertSignalLayer.value) {
    AlertSignalLayer.value.setVisible(false)
    if (clusterSource) clusterSource.getSource().clear()
  }
  // 如果是空间查询模式，重新激活交互
  if (searchType.value === 'spatial') {
    emit('clearQuery')
    emit('setQueryMode', queryMode.value)
  }
}

// ---- 空间查询方法 ----
const queryByPoint = (coordinate, tolerance = 1.0) => {
  queryResults.value = allAlertData.value.filter(item => {
    if (!item.longitude || !item.latitude) return false
    const dx = Math.abs(item.longitude - coordinate[0])
    const dy = Math.abs(item.latitude - coordinate[1])
    return dx <= tolerance && dy <= tolerance
  })
  currentPage.value = 1
  updateLayerFeatures(queryResults.value)
}

const queryByBox = (extent) => {
  const [minX, minY, maxX, maxY] = extent
  queryResults.value = allAlertData.value.filter(item => {
    if (!item.longitude || !item.latitude) return false
    return item.longitude >= minX && item.longitude <= maxX &&
           item.latitude >= minY && item.latitude <= maxY
  })
  currentPage.value = 1
  updateLayerFeatures(queryResults.value)
}

const queryByCircle = (center, radius) => {
  const [centerX, centerY] = center
  queryResults.value = allAlertData.value.filter(item => {
    if (!item.longitude || !item.latitude) return false
    const dx = item.longitude - centerX
    const dy = item.latitude - centerY
    const distance = Math.sqrt(dx * dx + dy * dy)
    return distance <= radius
  })
  currentPage.value = 1
  updateLayerFeatures(queryResults.value)
}

// ---- 数据加载 ----
const createsource = async () => {
  try {
    const response = await fetch('https://weather.cma.cn/api/map/alarm')
    const data = await response.json()
    if (data.code !== 0) throw new Error('API返回错误')
    allAlertData.value = data.data
  } catch (error) {
    console.warn('API请求失败，使用本地模拟数据:', error)
    allAlertData.value = view_3248485.data
  }

  allAlertData.value.forEach(item => {
    if (!item.longitude || !item.latitude) return
    const pointFeature = new Feature({
      geometry: new Point([item.longitude, item.latitude])
    })
    pointFeature.setProperties(item)
    pointFeatures.value.push(pointFeature)
  })

  clusterSource = new Cluster({
    distance: 0,
    source: new VectorSource({ features: [] })
  })
}

onMounted(async () => {
  await createsource()
  emit('setQueryMode', queryMode.value)

  AlertSignalLayer.value = new VectorLayer({
    name: 'AlertSignalLayer',
    source: clusterSource,
    visible: false,
    style: (feature) => {
      const features = feature.get('features')
      if (features.length > 5) {
        return new Style({
          image: new CircleStyle({
            radius: 18,
            fill: new Fill({ color: '#3399CC' }),
            stroke: new Stroke({ color: '#fff', width: 2 }),
          }),
          text: new Text({
            text: features.length.toString(),
            fill: new Fill({ color: '#fff' }),
            font: 'bold 14px sans-serif',
            textAlign: 'center',
            textBaseline: 'middle',
          }),
        })
      }
      const originalFeature = features[0]
      if (!originalFeature) return null
      const type = originalFeature.get('type')
      return new Style({
        image: new Icon({
          src: `/${type}.png`,
          scale: 0.65,
        }),
      })
    },
  })
})

defineExpose({
  queryByPoint,
  queryByBox,
  queryByCircle,
  clearQuery: clearAll
})
</script>

<style scoped>
.TyphoonWarning {
  width: 520px;
  min-height: 480px;
  border: 3px solid;
  margin: 0 auto;
  padding: 12px;
}
.query-panel {
  padding: 4px 0;
}
.thematic-panel {
  padding: 6px 8px;
  background: #f5f7fa;
  border-radius: 4px;
  margin-bottom: 8px;
}
.filter-row {
  margin-bottom: 8px;
  display: flex;
  gap: 8px;
  align-items: center;
}
.filter-row:last-child {
  margin-bottom: 0;
}
</style>
