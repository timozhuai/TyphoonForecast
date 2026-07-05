<template>
  <div class="NetworkAnalysis">
    <el-radio-group v-model="analysisMode" size="small" style="margin-bottom: 12px; width: 100%;">
      <el-radio-button value="route">路径规划</el-radio-button>
      <el-radio-button value="rescue">救援点分析</el-radio-button>
    </el-radio-group>

    <!-- 最短路径面板（多点路径规划） -->
    <div v-show="analysisMode === 'route'" class="analysis-panel">
      <div class="section-header">
        <span class="section-title">路径途经点</span>
        <el-button size="small" :type="isPicking ? 'success' : 'primary'" plain @click="toggleAddPoint">
          {{ isPicking ? '点击地图选取...' : '+ 添加路径点' }}
        </el-button>
      </div>

      <!-- 途经点列表 -->
      <div class="route-points-list" v-if="routePoints.length > 0">
        <div v-for="(pt, idx) in routePoints" :key="idx" class="route-point-item">
          <span class="rp-index" :class="{ 'rp-start': idx === 0, 'rp-end': idx === routePoints.length - 1 && routePoints.length > 1 }">
            {{ idx === 0 ? '起' : (idx === routePoints.length - 1 && routePoints.length > 1 ? '终' : idx + 1) }}
          </span>
          <span class="point-coord">{{ pt[0].toFixed(4) }}, {{ pt[1].toFixed(4) }}</span>
        </div>
      </div>
      <div v-else class="empty-tip">点击上方按钮后在地图上依次点选途经点</div>

      <div class="action-row" style="margin-top: 8px;">
        <el-button type="primary" size="small" :disabled="routePoints.length < 2 || loading" @click="calculateRoute">
          <span v-if="loading">计算中...</span>
          <span v-else>计算路径</span>
        </el-button>
        <el-button size="small" @click="clearRoute">清除</el-button>
        <span v-if="routeResult" class="result-info">
          总距离: {{ routeResult.total_distance_km.toFixed(1) }} km ({{ routeResult.segment_count }} 段)
        </span>
      </div>
    </div>

    <!-- 救援点分析面板 -->
    <div v-show="analysisMode === 'rescue'" class="analysis-panel">
      <!-- 受灾点管理区 -->
      <div class="section-header">
        <span class="section-title">受灾点管理</span>
        <el-button type="danger" size="small" plain @click="showAddForm" :disabled="formVisible">+ 添加受灾点</el-button>
      </div>

      <!-- 添加受灾点表单 -->
      <div v-if="formVisible" class="form-card">
        <div class="form-row">
          <span class="form-label">坐标</span>
          <span class="point-coord" v-if="disasterForm.coord">{{ disasterForm.coord[0].toFixed(4) }}, {{ disasterForm.coord[1].toFixed(4) }}</span>
          <span class="point-coord empty" v-else>未选取</span>
          <el-button size="small" :type="pickingTarget === 'disaster' ? 'success' : 'default'"
                     @click="togglePick('disaster')" style="margin-left: auto;">
            {{ pickingTarget === 'disaster' ? '点击地图...' : '选取' }}
          </el-button>
        </div>
        <div class="form-row">
          <span class="form-label">名称</span>
          <el-input v-model="disasterForm.name" size="small" placeholder="受灾点名称" style="flex: 1;" />
        </div>
        <div class="form-row">
          <span class="form-label">程度</span>
          <el-select v-model="disasterForm.severity" size="small" style="flex: 1;">
            <el-option label="重大" value="重大" />
            <el-option label="较大" value="较大" />
            <el-option label="一般" value="一般" />
          </el-select>
        </div>
        <div class="form-row">
          <span class="form-label">描述</span>
          <el-input v-model="disasterForm.description" size="small" placeholder="灾情描述" style="flex: 1;" />
        </div>
        <div class="form-row">
          <span class="form-label">报告人</span>
          <el-input v-model="disasterForm.reporter" size="small" placeholder="报告人" style="flex: 1;" />
        </div>
        <div class="form-row">
          <span class="form-label">电话</span>
          <el-input v-model="disasterForm.phone" size="small" placeholder="联系电话" style="flex: 1;" />
        </div>
        <div class="form-actions">
          <el-button type="primary" size="small" @click="submitDisasterPoint" :disabled="!disasterForm.coord || !disasterForm.name">
            提交
          </el-button>
          <el-button size="small" @click="formVisible = false; pickingTarget = null">取消</el-button>
        </div>
      </div>

      <!-- 受灾点列表 -->
      <div class="disaster-list" v-if="disasterPoints.length > 0">
        <div v-for="dp in disasterPoints" :key="dp.id" class="disaster-item"
             :class="{ active: selectedDisasterId === dp.id }">
          <div class="dp-header">
            <span class="dp-name">{{ dp.name }}</span>
            <el-tag :type="severityTagType(dp.severity)" size="small">{{ dp.severity }}</el-tag>
          </div>
          <div class="dp-coord">{{ dp.longitude.toFixed(4) }}, {{ dp.latitude.toFixed(4) }}</div>
          <div class="dp-status">{{ dp.status }}</div>
          <div class="dp-actions">
            <el-button size="small" :type="selectedDisasterId === dp.id ? 'primary' : 'default'"
                       @click="selectDisaster(dp)">
              {{ selectedDisasterId === dp.id ? '已选中' : '选择' }}
            </el-button>
            <el-button size="small" type="danger" plain @click="deleteDisasterPoint(dp.id)">删除</el-button>
          </div>
        </div>
      </div>
      <div v-else-if="!formVisible" class="empty-tip">暂无受灾点，点击上方按钮添加</div>

      <!-- 分析操作 -->
      <div class="action-row" style="margin-top: 10px;">
        <el-button type="primary" size="small" :disabled="!selectedDisasterId || loading" @click="runRescueAnalysis">
          <span v-if="loading">分析中...</span>
          <span v-else>最近救援点分析</span>
        </el-button>
        <el-button size="small" @click="clearRescue">清除分析</el-button>
      </div>

      <!-- 分析结果：医院列表 -->
      <div v-if="analysisResult" class="result-section">
        <div class="result-summary">
          <span>救援区医院: <b>{{ analysisResult.total_safe_hospitals }}</b> 所</span>
          <span style="margin-left: 12px;">覆盖医院: <b>{{ analysisResult.covering_count }}</b> 所</span>
        </div>
        <div v-if="analysisResult.safe_hospitals.length > 0" class="hospital-list">
          <div v-for="h in analysisResult.safe_hospitals" :key="h.id" class="hospital-item">
            <div class="h-name">{{ h.name }}</div>
            <div class="h-info">
              <span>{{ h.address || h.city || '' }}</span>
              <span class="h-distance">{{ h.distance_km }} km</span>
            </div>
          </div>
        </div>
        <div v-else class="empty-tip">未找到可到达的医院</div>
      </div>
    </div>

    <!-- 错误提示 -->
    <div v-if="errorMsg" class="error-msg">
      <el-alert :title="errorMsg" type="warning" :closable="false" show-icon />
    </div>

    <!-- 说明 -->
    <div class="tips">
      <p v-if="analysisMode === 'route'">点击"添加路径点"后在地图上依次点选途经点（第一个为起点，最后一个为终点），然后计算最短路径。路网范围：海南省。</p>
      <p v-else>添加受灾点后选择一个受灾点，点击"最近救援点分析"查看救援区内可到达的医院。预警点缓冲区5km，医院覆盖半径10km。</p>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, defineEmits, defineExpose, onMounted } from 'vue'

const emit = defineEmits([
  'setAnalysisMode', 'clearAnalysis',
  'routeRequested', 'rescueAnalysisReady',
  'addRoutePoint', 'pickDisaster'
])

// ---- 通用状态 ----
const analysisMode = ref('route') // 'route' | 'rescue'
const loading = ref(false)
const errorMsg = ref('')
const isPicking = ref(false) // 是否正在地图上添加路径点
const pickingTarget = ref(null) // 'disaster' | null (仅救援模式使用)

// ---- 多点路径规划状态 ----
const routePoints = ref([]) // [[lon, lat], ...]
const routeResult = ref(null) // { total_distance_km, segment_count }

// ---- 救援点分析状态 ----
const disasterPoints = ref([])
const selectedDisasterId = ref(null)
const formVisible = ref(false)
const disasterForm = ref({ coord: null, name: '', severity: '一般', description: '', reporter: '', phone: '' })
const analysisResult = ref(null)
const hospitals = ref([])

// ---- 模式切换 ----
watch(analysisMode, (newMode) => {
  clearAll()
  emit('setAnalysisMode', newMode)
})

onMounted(() => {
  emit('setAnalysisMode', analysisMode.value)
  fetchDisasterPoints()
  fetchHospitals()
})

// ---- 路径点添加/删除 ----
const toggleAddPoint = () => {
  if (isPicking.value) {
    isPicking.value = false
  } else {
    isPicking.value = true
    emit('addRoutePoint')
  }
}

const addRoutePoint = (coord) => {
  routePoints.value.push(coord)
  isPicking.value = false
  errorMsg.value = ''
}

// ---- 受灾点表单 ----
const showAddForm = () => {
  disasterForm.value = { coord: null, name: '', severity: '一般', description: '', reporter: '', phone: '' }
  formVisible.value = true
}

const togglePick = (target) => {
  if (pickingTarget.value === target) {
    pickingTarget.value = null
  } else {
    pickingTarget.value = target
    if (target === 'disaster') emit('pickDisaster')
  }
}

const stopPick = () => {
  pickingTarget.value = null
  isPicking.value = false
}

const setDisasterCoord = (coord) => {
  disasterForm.value.coord = coord
  stopPick()
}

const submitDisasterPoint = async () => {
  if (!disasterForm.value.coord || !disasterForm.value.name) return
  loading.value = true
  errorMsg.value = ''
  try {
    const resp = await fetch('/flask/disaster_points', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: disasterForm.value.name,
        severity: disasterForm.value.severity,
        description: disasterForm.value.description,
        reporter: disasterForm.value.reporter,
        phone: disasterForm.value.phone,
        longitude: disasterForm.value.coord[0],
        latitude: disasterForm.value.coord[1]
      })
    })
    const result = await resp.json()
    if (result.code === 200) {
      disasterPoints.value.unshift(result.data)
      selectedDisasterId.value = result.data.id
      formVisible.value = false
    } else {
      errorMsg.value = result.error || '添加受灾点失败'
    }
  } catch (e) {
    errorMsg.value = '网络错误，请确保Flask服务已启动'
  }
  loading.value = false
}

// ---- 受灾点列表操作 ----
const fetchDisasterPoints = async () => {
  try {
    const resp = await fetch('/flask/disaster_points')
    const result = await resp.json()
    if (result.code === 200) disasterPoints.value = result.data
  } catch (e) {
    console.warn('获取受灾点列表失败:', e)
  }
}

const deleteDisasterPoint = async (id) => {
  try {
    const resp = await fetch(`/flask/disaster_points/${id}`, { method: 'DELETE' })
    const result = await resp.json()
    if (result.code === 200) {
      disasterPoints.value = disasterPoints.value.filter(dp => dp.id !== id)
      if (selectedDisasterId.value === id) selectedDisasterId.value = null
    }
  } catch (e) {
    errorMsg.value = '删除失败'
  }
}

const selectDisaster = (dp) => {
  selectedDisasterId.value = dp.id
}

// ---- 救援点分析 ----
const fetchHospitals = async () => {
  try {
    const resp = await fetch('/flask/hospitals')
    const result = await resp.json()
    if (result.code === 200) hospitals.value = result.data
  } catch (e) {
    console.warn('获取医院列表失败:', e)
  }
}

const runRescueAnalysis = async () => {
  if (!selectedDisasterId.value) return
  loading.value = true
  errorMsg.value = ''

  let warningPoints = []
  try {
    const alarmResp = await fetch('https://weather.cma.cn/api/map/alarm')
    const alarmData = await alarmResp.json()
    if (alarmData.code === 0 && alarmData.data) {
      warningPoints = alarmData.data
        .filter(item => item.title && item.title.includes('海南') && item.longitude && item.latitude)
        .map(item => ({ lon: item.longitude, lat: item.latitude }))
    }
  } catch (e) {
    console.warn('获取预警数据失败，将不计算风险区:', e)
  }

  try {
    const resp = await fetch('/flask/rescue_analysis', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        disaster_id: selectedDisasterId.value,
        warning_points: warningPoints,
        warning_buffer_m: 5000,
        hospital_buffer_m: 10000
      })
    })
    const result = await resp.json()
    if (result.code === 200) {
      analysisResult.value = result.data
      emit('rescueAnalysisReady', result.data)
    } else {
      errorMsg.value = result.error || '分析失败'
    }
  } catch (e) {
    errorMsg.value = '分析请求失败，请确保Flask服务已启动'
  }
  loading.value = false
}

// ---- 路径计算（多点分段） ----
const calculateRoute = () => {
  if (routePoints.value.length < 2) return
  loading.value = true
  errorMsg.value = ''
  emit('routeRequested', { points: routePoints.value })
}

const setRouteResult = (result) => {
  routeResult.value = result
  loading.value = false
}

const setError = (msg) => {
  errorMsg.value = msg
  loading.value = false
}

// ---- 清除操作 ----
const clearRoute = () => {
  routePoints.value = []
  routeResult.value = null
  loading.value = false
  errorMsg.value = ''
  isPicking.value = false
  pickingTarget.value = null
  emit('clearAnalysis')
}

const clearRescue = () => {
  selectedDisasterId.value = null
  analysisResult.value = null
  errorMsg.value = ''
  pickingTarget.value = null
  emit('clearAnalysis')
}

const clearAll = () => {
  routePoints.value = []
  routeResult.value = null
  selectedDisasterId.value = null
  analysisResult.value = null
  formVisible.value = false
  errorMsg.value = ''
  isPicking.value = false
  pickingTarget.value = null
  emit('clearAnalysis')
}

const activate = () => {
  emit('setAnalysisMode', analysisMode.value)
}

// ---- 辅助函数 ----
const severityTagType = (severity) => {
  if (severity === '重大') return 'danger'
  if (severity === '较大') return 'warning'
  return 'info'
}

defineExpose({
  addRoutePoint,
  setDisasterCoord,
  setRouteResult,
  setError,
  clearAll,
  activate,
  stopPick
})
</script>

<style scoped>
.NetworkAnalysis {
  width: 400px;
  padding: 12px;
  border: 3px solid;
  margin: 0 auto;
  max-height: 80vh;
  overflow-y: auto;
}
.analysis-panel {
  padding: 4px 0;
}
.point-info {
  margin-bottom: 10px;
}
.point-row {
  display: flex;
  align-items: center;
  margin-bottom: 6px;
  gap: 8px;
}
.point-label {
  display: inline-block;
  width: 40px;
  text-align: center;
  color: #fff;
  font-size: 12px;
  padding: 2px 0;
  border-radius: 3px;
  flex-shrink: 0;
}
.point-coord {
  font-size: 13px;
  color: #333;
  font-family: monospace;
}
.point-coord.empty {
  color: #909399;
  font-family: inherit;
}
.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}
.section-title {
  font-size: 14px;
  font-weight: bold;
  color: #333;
}
.route-points-list {
  margin-bottom: 8px;
  max-height: 180px;
  overflow-y: auto;
}
.route-point-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 8px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  margin-bottom: 4px;
  background: #fff;
}
.route-point-item:hover {
  background: #f5f7fa;
}
.rp-index {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #909399;
  color: #fff;
  font-size: 11px;
  font-weight: bold;
  flex-shrink: 0;
}
.rp-start {
  background: #67c23a;
}
.rp-end {
  background: #f56c6c;
}
.form-card {
  background: #f5f7fa;
  border-radius: 6px;
  padding: 10px;
  margin-bottom: 10px;
}
.form-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}
.form-label {
  font-size: 13px;
  color: #666;
  width: 50px;
  flex-shrink: 0;
  text-align: right;
}
.form-actions {
  display: flex;
  gap: 8px;
  margin-top: 4px;
}
.disaster-list {
  margin-bottom: 6px;
  max-height: 200px;
  overflow-y: auto;
}
.disaster-item {
  padding: 8px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  margin-bottom: 6px;
  background: #fff;
  transition: all 0.2s;
}
.disaster-item:hover {
  border-color: #c0c4cc;
}
.disaster-item.active {
  border-color: #409eff;
  background: #ecf5ff;
}
.dp-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 4px;
}
.dp-name {
  font-size: 13px;
  font-weight: bold;
}
.dp-coord {
  font-size: 12px;
  color: #909399;
  font-family: monospace;
}
.dp-status {
  font-size: 12px;
  color: #e6a23c;
  margin: 2px 0 4px;
}
.dp-actions {
  display: flex;
  gap: 6px;
}
.empty-tip {
  text-align: center;
  color: #909399;
  font-size: 13px;
  padding: 12px 0;
}
.result-section {
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px solid #ebeef5;
}
.result-summary {
  font-size: 13px;
  color: #606266;
  margin-bottom: 8px;
}
.result-summary b {
  color: #409eff;
}
.hospital-list {
  max-height: 200px;
  overflow-y: auto;
}
.hospital-item {
  padding: 6px 8px;
  border-bottom: 1px solid #f0f0f0;
}
.hospital-item:last-child {
  border-bottom: none;
}
.h-name {
  font-size: 13px;
  font-weight: bold;
  color: #333;
}
.h-info {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #909399;
}
.h-distance {
  color: #67c23a;
  font-weight: bold;
}
.action-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.result-info {
  font-size: 13px;
  color: #67c23a;
  font-weight: bold;
}
.error-msg {
  margin-top: 8px;
}
.tips {
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px solid #ebeef5;
}
.tips p {
  font-size: 12px;
  color: #909399;
  margin: 0;
  line-height: 1.5;
}
</style>
