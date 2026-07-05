<template>
  <div class="ComprehensiveAnalysis">
    <el-tabs v-model="activeTab" type="border-card">
      <!-- 统计概览 -->
      <el-tab-pane label="统计概览" name="overview">
        <div class="stats-grid">
          <div class="stat-card">
            <div class="stat-value">{{ stats.typhoonCount }}</div>
            <div class="stat-label">台风总数</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">{{ stats.warningCount }}</div>
            <div class="stat-label">预警信号</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">{{ stats.redCount }}</div>
            <div class="stat-label" style="color: #f56c6c;">红色预警</div>
          </div>
          <div class="stat-card">
            <div class="stat-value">{{ stats.orangeCount }}</div>
            <div class="stat-label" style="color: #e6a23c;">橙色预警</div>
          </div>
        </div>
        <div class="chart-container">
          <div ref="warningTypeChart" class="chart"></div>
        </div>
      </el-tab-pane>

      <!-- 台风对比 -->
      <el-tab-pane label="台风对比" name="compare">
        <div class="filter-row">
          <el-select v-model="selectedTyphoons" multiple placeholder="选择台风进行对比" size="small" style="width: 100%;" filterable>
            <el-option v-for="t in typhoonOptions" :key="t.tybh" :label="`${t.zh_name} (${t.tybh})`" :value="t.tybh" />
          </el-select>
        </div>
        <div class="filter-row">
          <el-button type="primary" size="small" @click="compareTyphoons" :disabled="selectedTyphoons.length < 2">对比分析</el-button>
        </div>
        <div class="chart-container" v-show="comparisonData">
          <div ref="compareChart" class="chart"></div>
        </div>
        <div v-show="comparisonData" class="comparison-table">
          <el-table :data="comparisonData" border stripe size="small" height="200">
            <el-table-column prop="name" label="台风" width="100" />
            <el-table-column prop="maxWind" label="最大风速" width="90">
              <template #default="{ row }">{{ row.maxWind }} 级</template>
            </el-table-column>
            <el-table-column prop="minPressure" label="最低气压" width="90">
              <template #default="{ row }">{{ row.minPressure }} hPa</template>
            </el-table-column>
            <el-table-column prop="trackPoints" label="轨迹点数" width="90" />
          </el-table>
        </div>
      </el-tab-pane>

      <!-- 缓冲区分析 -->
      <el-tab-pane label="台风影响范围" name="buffer">
        <div class="buffer-panel">
          <p class="tip-text">选择台风后，可在地图上显示其影响范围缓冲区（基于风圈半径）</p>
          <div class="filter-row">
            <el-select v-model="bufferTyphoon" placeholder="选择台风" size="small" style="width: 200px;" filterable>
              <el-option v-for="t in typhoonOptions" :key="t.tybh" :label="`${t.zh_name} (${t.tybh})`" :value="t.tybh" />
            </el-select>
          </div>
          <div class="filter-row">
            <el-button type="primary" size="small" @click="showBuffer" :disabled="!bufferTyphoon">显示缓冲区</el-button>
            <el-button size="small" @click="clearBuffer">清除</el-button>
          </div>
        </div>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, nextTick, defineEmits, defineExpose } from 'vue'
import * as echarts from 'echarts'

const emit = defineEmits(['showBuffer', 'clearBuffer'])

const activeTab = ref('overview')
const warningTypeChart = ref(null)
const compareChart = ref(null)

// 统计数据
const stats = ref({
  typhoonCount: 0,
  warningCount: 0,
  redCount: 0,
  orangeCount: 0
})

// 台风列表
const typhoonOptions = ref([])
const selectedTyphoons = ref([])
const bufferTyphoon = ref(null)
const comparisonData = ref(null)

// 图表实例
let warningChartInstance = null
let compareChartInstance = null

// 加载台风列表
const loadTyphoonList = async () => {
  try {
    const response = await fetch('http://127.0.0.1:5000/all_typhoon')
    const result = await response.json()
    if (result.code === 200) {
      typhoonOptions.value = result.data
      stats.value.typhoonCount = result.data.length
    }
  } catch (e) {
    console.warn('加载台风列表失败:', e)
  }
}

// 加载预警统计
const loadWarningStats = async () => {
  try {
    const response = await fetch('https://weather.cma.cn/api/map/alarm')
    const result = await response.json()
    if (result.code === 0) {
      const data = result.data
      stats.value.warningCount = data.length
      
      // 按类型统计
      const typeCount = {}
      let redCount = 0
      let orangeCount = 0
      
      data.forEach(item => {
        // 提取类型
        const types = ['台风','暴雨','暴雪','寒潮','大风','沙尘暴','高温','干旱','雷电','冰雹','霜冻','大雾','霾','道路结冰','森林火险','雷暴大风','强降雨']
        for (const type of types) {
          if (item.title && item.title.includes(type)) {
            typeCount[type] = (typeCount[type] || 0) + 1
            break
          }
        }
        
        // 提取等级
        if (item.headline) {
          const m = item.headline.match(/\[(.+?)\]/)
          if (m) {
            const text = m[1]
            if (text.includes('特别严重') || text.includes('I级') || text.includes('Ⅰ级')) redCount++
            else if (text.includes('严重') || text.includes('II级') || text.includes('Ⅱ级')) orangeCount++
          }
        }
      })
      
      stats.value.redCount = redCount
      stats.value.orangeCount = orangeCount
      
      // 绘制预警类型分布图
      nextTick(() => {
      renderWarningTypeChart(typeCount)
    })
    }
  } catch (e) {
    console.warn('加载预警统计失败:', e)
  }
}

// 渲染预警类型分布图
const renderWarningTypeChart = (typeCount) => {
  if (!warningTypeChart.value) return

  // DOM 尺寸为零（面板隐藏时）延迟到元素可见再初始化
  if (warningTypeChart.value.clientWidth === 0 || warningTypeChart.value.clientHeight === 0) {
    const observer = new ResizeObserver(() => {
      if (warningTypeChart.value && warningTypeChart.value.clientWidth > 0) {
        observer.disconnect()
        renderWarningTypeChart(typeCount)
      }
    })
    observer.observe(warningTypeChart.value)
    return
  }

  if (warningChartInstance) {
    warningChartInstance.dispose()
  }
  warningChartInstance = echarts.init(warningTypeChart.value)
  
  const data = Object.entries(typeCount)
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 10)
  
  warningChartInstance.setOption({
    title: { text: '预警类型分布 (Top 10)', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: data.map(d => d.name), axisLabel: { rotate: 30 } },
    yAxis: { type: 'value' },
    series: [{
      type: 'bar',
      data: data.map(d => d.value),
      itemStyle: { color: '#409eff' }
    }]
  })
}

// 对比台风
const compareTyphoons = async () => {
  if (selectedTyphoons.value.length < 2) return
  
  comparisonData.value = []
  
  for (const tybh of selectedTyphoons.value) {
    try {
      const response = await fetch(`http://127.0.0.1:5000/typhoon_track/${tybh}`)
      const result = await response.json()
      if (result.code === 200 && result.data.length > 0) {
        const track = result.data
        const name = track[0].zh_name || tybh
        
        // 计算统计数据
        let maxWind = 0
        let minPressure = 9999
        track.forEach(p => {
          if (p.wind_speed > maxWind) maxWind = p.wind_speed
          if (p.pressure && p.pressure < minPressure) minPressure = p.pressure
        })
        

        comparisonData.value.push({
          tybh,
          name,
          maxWind,
          minPressure: minPressure === 9999 ? '-' : minPressure,
          trackPoints: track.length,     
        })
      }
    } catch (e) {
      console.warn(`加载台风 ${tybh} 数据失败:`, e)
    }
  }
  
  // 渲染对比图表
  nextTick(() => {
    renderCompareChart()
  })
}


// 渲染对比图表
const renderCompareChart = () => {
  if (!compareChart.value || !comparisonData.value) return

  // DOM 尺寸为零时延迟初始化
  if (compareChart.value.clientWidth === 0 || compareChart.value.clientHeight === 0) {
    const observer = new ResizeObserver(() => {
      if (compareChart.value && compareChart.value.clientWidth > 0) {
        observer.disconnect()
        renderCompareChart()
      }
    })
    observer.observe(compareChart.value)
    return
  }

  if (compareChartInstance) {
    compareChartInstance.dispose()
  }
  compareChartInstance = echarts.init(compareChart.value)
  
  const names = comparisonData.value.map(d => d.name)
  
  compareChartInstance.setOption({
    title: { text: '台风强度对比', left: 'center', textStyle: { fontSize: 14 } },
    tooltip: { trigger: 'axis' },
    legend: { data: ['最大风速(m/s)', '最低气压(hPa)'], bottom: 0 },
    grid: { left: '3%', right: '4%', bottom: '15%', containLabel: true },
    xAxis: { type: 'category', data: names },
    yAxis: [
      { type: 'value', name: '风速(级)', position: 'left' },
      { type: 'value', name: '气压(hPa)', position: 'right', inverse: true }
    ],
    series: [
      {
        name: '最大风速(m/s)',
        type: 'bar',
        data: comparisonData.value.map(d => d.maxWind),
        itemStyle: { color: '#409eff' }
      },
      {
        name: '最低气压(hPa)',
        type: 'line',
        yAxisIndex: 1,
        data: comparisonData.value.map(d => d.minPressure === '-' ? null : d.minPressure),
        itemStyle: { color: '#f56c6c' }
      }
    ]
  })
}

// 显示缓冲区
const showBuffer = () => {
  if (!bufferTyphoon.value) return
  emit('showBuffer', bufferTyphoon.value)
}

// 清除缓冲区
const clearBuffer = () => {
  emit('clearBuffer')
}

// 窗口大小变化时重绘图表
const handleResize = () => {
  if (warningChartInstance) warningChartInstance.resize()
  if (compareChartInstance) compareChartInstance.resize()
}

onMounted(() => {
  loadTyphoonList()
  loadWarningStats()
  window.addEventListener('resize', handleResize)
})

// 切换标签时重绘图表
watch(activeTab, () => {
  nextTick(() => {
    if (warningChartInstance) warningChartInstance.resize()
    if (compareChartInstance) compareChartInstance.resize()
  })
})

defineExpose({
  loadTyphoonList,
  loadWarningStats
})
</script>

<style scoped>
.ComprehensiveAnalysis {
  width: 420px;
  padding: 8px;
}
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  margin-bottom: 12px;
}
.stat-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 8px;
  padding: 10px;
  text-align: center;
}
.stat-value {
  font-size: 22px;
  font-weight: bold;
  color: #fff;
}
.stat-label {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.85);
  margin-top: 4px;
}
.chart-container {
  margin-top: 12px;
}
.chart {
  width: 100%;
  height: 220px;
}
.filter-row {
  margin-bottom: 10px;
}
.tip-text {
  font-size: 12px;
  color: #909399;
  margin: 0 0 10px 0;
}
.comparison-table {
  margin-top: 12px;
}
.buffer-panel {
  padding: 8px;
}
</style>
