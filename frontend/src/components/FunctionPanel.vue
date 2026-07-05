<template>
  <div class="layout">
    <el-container class="layout-container">
      <el-aside  class="sidebar">
        <el-menu
          class="menu"
          background-color="#545c64"
          text-color="#fff"
          active-text-color="#ffd04b"
          @select="handleAsideSelect"
        >
        <div class="menu-title">功能面板</div>
          <el-menu-item index="typhoon-list">
            <el-icon><List /></el-icon>
            <span>台风列表</span>
          </el-menu-item>
          <el-menu-item index="typhoon-warning">
            <el-icon><Warning /></el-icon>
            <span>预警信号</span>
          </el-menu-item>
          <el-menu-item index="network-analysis">
            <el-icon><MapLocation /></el-icon>
            <span>路径规划</span>
          </el-menu-item>
          <el-menu-item index="comprehensive-analysis">
            <el-icon><PieChart /></el-icon>
            <span>数据概览</span>
          </el-menu-item>
        </el-menu>
      </el-aside>

      <el-container class="content">
        <el-header class="headerCss">
          <div style="display: flex; height: 100%; align-items: center;justify-content: space-between;">
              <div class="system-title">台风预警与可视化系统</div>
          </div>
        </el-header>

        <el-main class="main">
        <!-- 通过v-if来控制不同内容的显示 -->
          <div class="map-layer">
            <slot name="BaseMap"></slot>
          </div>
          <div v-show="currentList === 'typhoon-list'" class="panel panel-list">
            <slot name="TyphoonList"></slot>
          </div>
          <div v-show="iswarn === 'typhoon-warning'" class="panel panel-warning">
            <slot name="TyphoonWarning"></slot>
          </div>
          <div v-show="isNetwork === 'network-analysis'" class="panel panel-network">
            <slot name="PathPlanning"></slot>
          </div>
          <div v-show="isComprehensive === 'comprehensive-analysis'" class="panel panel-comprehensive">
            <slot name="DataOverview"></slot>
          </div>
          <div class="tools">
          <el-tooltip placement="left" effect="light" popper-class="too">
          <template #content>
            <el-button :icon="ScaleToOriginal" class="butto" @click="emit('update:data1', !data1)">距离量算</el-button>
            <br />
            <el-button :icon="Crop" class="butto" @click="emit('update:data2', !data2)" >面积量算</el-button>
            <br />
            <el-button :icon="Delete" class="butto" @click="emit('update:data4', !data4)">清除图形</el-button>
            <br />
            <el-button :icon="MapLocation" class="butto" @click="emit('update:data5', !data5)">影像底图</el-button>
            <br />
            <el-button :icon="MapLocation" class="butto" @click="emit('update:data6', !data6)">矢量底图</el-button>
          </template>
          <el-icon :size="40" color="gray"><Grid /></el-icon>
          </el-tooltip>
         </div>

          <!-- 图例面板 -->
          <div class="legend-panel" v-show="legendVisible">
            <div class="legend-section">
              <div class="legend-title">台风轨迹</div>
              <div class="legend-item">
                <span class="legend-color" style="background: #02ff02;"></span>
                <span class="legend-text">6-7级</span>
              </div>
              <div class="legend-item">
                <span class="legend-color" style="background: #0264ff;"></span>
                <span class="legend-text">8-9级</span>
              </div>
              <div class="legend-item">
                <span class="legend-color" style="background: #fffb05;"></span>
                <span class="legend-text">10-11级</span>
              </div>
              <div class="legend-item">
                <span class="legend-color" style="background: #ffac05;"></span>
                <span class="legend-text">12-13级</span>
              </div>
              <div class="legend-item">
                <span class="legend-color" style="background: #f00f00;"></span>
                <span class="legend-text">14-15级</span>
              </div>
              <div class="legend-item">
                <span class="legend-color" style="background: #b10021;"></span>
                <span class="legend-text">16级以上</span>
              </div>
              <div class="legend-item">
                <span class="legend-line" style="background: #595959;"></span>
                <span class="legend-text">移动路径</span>
              </div>
              <div class="legend-item">
                <span class="legend-area" style="background: rgba(230,165,53,0.2); border-color: rgb(230,165,53);"></span>
                <span class="legend-text">七级风圈</span>
              </div>
            </div>
            <div class="legend-section">
              <div class="legend-title">救援分析</div>
              <div class="legend-item">
                <span class="legend-area" style="background: rgba(0,200,0,0.2); border-color: #00c800;"></span>
                <span class="legend-text">安全区域</span>
              </div>
              <div class="legend-item">
                <span class="legend-area" style="background: rgba(255,0,0,0.25); border-color: #ff0000;"></span>
                <span class="legend-text">风险区域</span>
              </div>
              <div class="legend-item">
                <span class="legend-area" style="background: rgba(0,100,255,0.15); border-color: #0064ff;"></span>
                <span class="legend-text">医院覆盖区</span>
              </div>
              <div class="legend-item">
                <span class="legend-dot" style="background: #ff0000;"></span>
                <span class="legend-text">受灾点</span>
              </div>
              <div class="legend-item">
                <span class="legend-dot" style="background: #0066ff;"></span>
                <span class="legend-text">可到达医院</span>
              </div>
            </div>
            <div class="legend-section">
              <div class="legend-title">其他</div>
              <div class="legend-item">
                <span class="legend-line" style="background: rgb(237,41,51);"></span>
                <span class="legend-text">24h警戒线</span>
              </div>
              <div class="legend-item">
                <span class="legend-line dashed" style="background: blue;"></span>
                <span class="legend-text">48h警戒线</span>
              </div>
            </div>
          </div>
          <div class="legend-toggle" @click="legendVisible = !legendVisible">
            <span v-if="legendVisible">收起图例</span>
            <span v-else>图例</span>
          </div>
        </el-main>

        <el-footer height="20px"></el-footer>
      </el-container>
    </el-container>
  </div>
</template>

<script setup>
import { ref , watch } from 'vue'
import { Grid, Crop, ScaleToOriginal,Delete,MapLocation,List,Warning,PieChart, } from '@element-plus/icons-vue'
// 是否展示预警信号
const iswarn=ref(null)
const isNetwork=ref(null)
const isComprehensive=ref(null)
const currentList=ref(null)
const legendVisible = ref(true)
// 选择模式
const props = defineProps({
    data1:Boolean,
    data2:Boolean,
    data4:Boolean,
    data5:Boolean,
    data6:Boolean,
})
const emit = defineEmits(['asideEvent','networkEvent','comprehensiveEvent','update:data1','update:data2','update:data4','update:data5','update:data6'])
// 传出事件携带预警信号控制
watch(iswarn, () => {
  emit('asideEvent', iswarn.value)
})
watch(isNetwork, () => {
  emit('networkEvent', isNetwork.value)
})
watch(isComprehensive, () => {
  emit('comprehensiveEvent', isComprehensive.value)
})
function handleAsideSelect(key) {
  switch (key) {
        case "typhoon-list":
      currentList.value = currentList.value === key ? null : key;          
        break
        case "typhoon-warning":
      iswarn.value = iswarn.value === key ? null : key;
        break
        case "network-analysis":
      isNetwork.value = isNetwork.value === key ? null : key;
        break
        case "comprehensive-analysis":
      isComprehensive.value = isComprehensive.value === key ? null : key;
        break
}
}
</script>

<style scoped>
.layout{
  width:100vw;
  height:100vh;
  overflow: hidden;
}
.layout-container {
  height: 100%;
}
.sidebar{
  width: 180px;
  overflow:hidden;
  background: #1f2d3d;
  
}
.menu {
  width: 180px;
  height: 100%;
}
.menu-title {
  height: 56px;
  display: flex;
  padding-left: 25px;
  align-items: center;
  font-size: 16px;
  font-weight: 500;
  box-shadow: 0 1px 4px #00152914;
  color: #fff;
}
.content {
  height: 100%;
  position: relative;
}

.header {
  height: 56px;
  padding: 0 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: linear-gradient(90deg, #0f3c68, #1769aa);
  color: #fff;
  box-shadow: 0 2px 8px rgba(0, 21, 41, 0.2);
  z-index: 99;
}
.system-title {
  font-size: 20px;
  font-weight: 700;
  letter-spacing: 1px;
}
.user-info {
  font-size: 14px;
  opacity: 0.9;
}
.main {
  position: relative;
  overflow:hidden;
  padding: 0;
  margin: 0;
  background: #e8eef5;
}
.map-layer {
  width: 100%;
  height: 100%;
}
.panel {
  position: absolute;
  top: 16px;
  z-index: 1;
  background: rgba(255, 255, 255, 0.94);
  border-radius: 8px;
  box-shadow: 0 6px 20px rgba(0, 21, 41, 0.18);
  overflow: hidden;
}
.panel-list {
  left: 16px;
}
.panel-warning {
  right: 50px;
}
.panel-network {
  right: 50px;
}
.panel-comprehensive {
  right: 50px;
}
.panel-track {
  right: 16px;
}
.tools {
  position: absolute;
  top: 100px;
  right: 16px;
  z-index: 1;
}
.legend-panel {
  position: absolute;
  bottom: 40px;
  right: 16px;
  z-index: 2;
  background: rgba(255, 255, 255, 0.92);
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.15);
  padding: 10px 14px;
  max-height: 60vh;
  overflow-y: auto;
  min-width: 130px;
}
.legend-section {
  margin-bottom: 8px;
}
.legend-section:last-child {
  margin-bottom: 0;
}
.legend-title {
  font-size: 12px;
  font-weight: bold;
  color: #333;
  margin-bottom: 4px;
  padding-bottom: 2px;
  border-bottom: 1px solid #eee;
}
.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 2px 0;
}
.legend-text {
  font-size: 11px;
  color: #555;
}
.legend-color {
  display: inline-block;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  border: 1px solid rgba(0,0,0,0.15);
  flex-shrink: 0;
}
.legend-dot {
  display: inline-block;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  border: 2px solid #fff;
  box-shadow: 0 0 0 1px rgba(0,0,0,0.2);
  flex-shrink: 0;
}
.legend-line {
  display: inline-block;
  width: 20px;
  height: 3px;
  border-radius: 1px;
  flex-shrink: 0;
}
.legend-line.dashed {
  background: repeating-linear-gradient(90deg, currentColor 0, currentColor 4px, transparent 4px, transparent 7px) !important;
  height: 2px;
}
.legend-area {
  display: inline-block;
  width: 16px;
  height: 12px;
  border: 2px solid;
  border-radius: 2px;
  flex-shrink: 0;
}
.legend-toggle {
  position: absolute;
  bottom: 12px;
  right: 16px;
  z-index: 2;
  background: rgba(255, 255, 255, 0.9);
  border-radius: 4px;
  padding: 4px 10px;
  font-size: 12px;
  color: #409eff;
  cursor: pointer;
  box-shadow: 0 1px 6px rgba(0, 0, 0, 0.12);
  user-select: none;
}
.legend-toggle:hover {
  background: #ecf5ff;
}
</style>
