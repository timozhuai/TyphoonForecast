<template>
  <FunctionPanel @asideEvent="getiswarn" @networkEvent="getNetworkMode" @comprehensiveEvent="getComprehensiveMode" v-model:data1="data1" v-model:data2="data2" v-model:data4="data4" v-model:data5="data5" v-model:data6="data6">
    <template #TyphoonList><TyphoonList @dataEvent="gettrack"/></template>
    <template #TyphoonWarning><TyphoonWarning ref="typhoonWarningRef" @layerEvent="getsignallayer" @setQueryMode="setQueryMode" @clearQuery="clearQuery" /></template>
    <template #PathPlanning><PathPlanning ref="pathPlanningRef" @setAnalysisMode="setNetworkMode" @clearAnalysis="clearAnalysis" @routeRequested="onRouteRequested" @rescueAnalysisReady="onRescueAnalysisReady" @addRoutePoint="onAddRoutePoint" @pickDisaster="onPickDisaster" /></template>
    <template #DataOverview><DataOverview ref="dataOverviewRef" @showBuffer="onShowBuffer" @clearBuffer="onClearBuffer" /></template>
    <!--  ref="baseMapRef"实现childRef.value = basemap组件实例 -->
    <template #BaseMap><BaseMap ref="baseMapRef" v-model:data1="data1" v-model:data2="data2" v-model:data4="data4" v-model:data5="data5" v-model:data6="data6" :tybh="tybh" :AlertSignalLayer="AlertSignalLayer" :iswarn="iswarn" :warningRef="typhoonWarningRef" :networkMode="networkMode" @networkPointSelected="onNetworkPointSelected" @routeResultReady="onRouteResultReady" /></template>
  </FunctionPanel>
</template>

<script setup>
import FunctionPanel from "./components/FunctionPanel.vue"
import TyphoonList from './views/TyphoonList.vue';
import TyphoonWarning from './views/TyphoonWarning.vue';
import PathPlanning from './views/PathPlanning.vue';
import DataOverview from './views/DataOverview.vue';
import BaseMap from './components/BaseMap.vue';
import { ref, watch, onMounted, nextTick } from 'vue'
const tybh = ref([]);
const AlertSignalLayer = ref(null);
const iswarn = ref('');
const networkMode = ref(null);
const data1 = ref(null);
const data2 = ref(null);
const data4 = ref(null);
const data5 = ref(null);
const data6 = ref(null);
const typhoonWarningRef = ref(null);
const baseMapRef = ref(null);
const pathPlanningRef = ref(null);
const dataOverviewRef = ref(null);
const gettrack = (data) => {
  tybh.value = data;
};
const getsignallayer = (layer) => {
  AlertSignalLayer.value = layer;
};
const getiswarn = (aside) => {
  iswarn.value = aside;
  if (baseMapRef.value && baseMapRef.value.setTyphoonWarningRef) {
    baseMapRef.value.setTyphoonWarningRef(typhoonWarningRef);
  }
};
const getNetworkMode = (mode) => {
  networkMode.value = mode;
  if (mode && pathPlanningRef.value && pathPlanningRef.value.activate) {
    pathPlanningRef.value.activate();
  }
  if (!mode && baseMapRef.value && baseMapRef.value.clearAnalysis) {
    baseMapRef.value.clearAnalysis();
  }
};
const setNetworkMode = (mode) => {
  if (baseMapRef.value && baseMapRef.value.setNetworkMode) {
    baseMapRef.value.setNetworkMode(mode);
  }
};
const clearAnalysis = () => {
  if (baseMapRef.value && baseMapRef.value.clearAnalysis) {
    baseMapRef.value.clearAnalysis();
  }
};
const onRouteRequested = (params) => {
  if (baseMapRef.value && baseMapRef.value.updateMultiRouteWms) {
    baseMapRef.value.updateMultiRouteWms(params);
  }
};
const onNetworkPointSelected = (data) => {
  const comp = pathPlanningRef.value
  if (!comp) return
  if (data.type === 'routePoint') {
    comp.addRoutePoint(data.coordinate)
  } else if (data.type === 'disaster') {
    comp.setDisasterCoord(data.coordinate)
    comp.stopPick()
  }
};
const onRouteResultReady = (data) => {
  const comp = pathPlanningRef.value
  if (!comp) return
  if (data.error) {
    comp.setError(data.error)
  } else {
    comp.setRouteResult({ total_distance_km: data.total_distance_km, segment_count: data.segment_count })
  }
};
const onAddRoutePoint = () => {
  if (baseMapRef.value && baseMapRef.value.startNetworkPick) {
    baseMapRef.value.startNetworkPick('addRoutePoint')
  }
};
const onPickDisaster = () => {
  if (baseMapRef.value && baseMapRef.value.startNetworkPick) {
    baseMapRef.value.startNetworkPick('disaster')
  }
};
const onRescueAnalysisReady = (data) => {
  if (baseMapRef.value && baseMapRef.value.showRescueAnalysis) {
    baseMapRef.value.showRescueAnalysis(data)
  }
};
const setQueryMode = (mode) => {
  if (baseMapRef.value && baseMapRef.value.setQueryMode) {
    baseMapRef.value.setQueryMode(mode);
  }
};
const clearQuery = () => {
  if (baseMapRef.value && baseMapRef.value.clearQuery) {
    baseMapRef.value.clearQuery();
  }
};
const getComprehensiveMode = (mode) => {
  // 综合分析面板显示/隐藏
};
const onShowBuffer = (tybh) => {
  if (baseMapRef.value && baseMapRef.value.showTyphoonBuffer) {
    baseMapRef.value.showTyphoonBuffer(tybh);
  }
};
const onClearBuffer = () => {
  if (baseMapRef.value && baseMapRef.value.clearTyphoonBuffer) {
    baseMapRef.value.clearTyphoonBuffer();
  }
};

onMounted(() => {
  nextTick(() => {
    if (baseMapRef.value && baseMapRef.value.setTyphoonWarningRef && typhoonWarningRef.value) {
      baseMapRef.value.setTyphoonWarningRef(typhoonWarningRef);
    }
  });
});

watch(typhoonWarningRef, (newVal) => {
  if (newVal && baseMapRef.value && baseMapRef.value.setTyphoonWarningRef) {
    baseMapRef.value.setTyphoonWarningRef(typhoonWarningRef);
  }
});
</script>

<style>
#app {
  font-family: Avenir, Helvetica, Arial, sans-serif;
  text-align: center;
  color: #2c3e50;
}
</style>