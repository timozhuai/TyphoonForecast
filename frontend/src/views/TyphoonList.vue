<template>
  <div class="TyphoonList">
    <!-- 专题检索 -->
    <div class="search-panel">
      <el-input
        v-model="searchKeyword"
        placeholder="搜索台风名称或编号"
        clearable
        size="small"
        style="width: 220px;"
      />
      <el-select v-model="filterYear" placeholder="年份" clearable size="small" style="width: 100px;">
        <el-option v-for="y in yearOptions" :key="y" :label="y + '年'" :value="y" />
      </el-select>
      <el-button type="primary" size="small" @click="doSearch">检索</el-button>
      <el-button size="small" @click="resetSearch">重置</el-button>
    </div>

    <!-- 结果统计 -->
    <div class="result-info">
      <span v-if="searchKeyword || filterYear" style="color: #409eff;">
        筛选结果：{{ filteredData.length }} 条
      </span>
      <span v-else style="color: #909399;">
        共 {{ (tableData || []).length }} 条台风记录
      </span>
    </div>

    <!-- 台风表格 -->
    <el-table ref="table" :data="paginatedData" stripe border height="260" width="100" @selection-change="handleSelectionChange">
      <el-table-column type="selection" width="55" />
      <el-table-column
        v-for="col of tableColumns"
        :key="col.data"
        :prop="col.data"
        :label="col.label" />
    </el-table>

    <!-- 分页 -->
    <el-pagination
      v-model:current-page="currentPage"
      v-model:page-size="pageSize"
      :page-sizes="[10, 20, 50]"
      :total="filteredData.length"
      layout="total, sizes, prev, pager, next"
      @size-change="handleSizeChange"
      @current-change="handleCurrentChange"
      style="margin-top: 8px; text-align: right;"
    />
  </div>
</template>

<script setup>
import { onMounted, ref, watch, nextTick, computed } from "vue"

const tableData = ref([])
const table = ref(null)
const tybh = ref([])
const emit = defineEmits(['dataEvent'])

// 筛选条件
const searchKeyword = ref('')
const filterYear = ref(null)
const currentPage = ref(1)
const pageSize = ref(10)

watch(tybh, () => {
  emit('dataEvent', tybh.value)
})

const tableColumns = [
  { label: "编号", data: "tybh" },
  { label: "中文名", data: "zh_name" },
  { label: "英文名", data: "en_name" },
]

// 从编号中提取年份（编号前4位）
const extractYear = (tybh) => {
  if (!tybh || tybh.length < 4) return null
  return parseInt(tybh.substring(0, 4), 10)
}

// 年份选项
const yearOptions = computed(() => {
  const years = new Set()
  tableData.value.forEach(item => {
    const y = extractYear(item.tybh)
    if (y) years.add(y)
  })
  return [...years].sort((a, b) => b - a)
})

// 筛选结果
const filteredData = computed(() => {
  let data = tableData.value || []
  if (searchKeyword.value) {
    const kw = searchKeyword.value.toLowerCase()
    data = data.filter(item =>
      (item.tybh && item.tybh.toLowerCase().includes(kw)) ||
      (item.zh_name && item.zh_name.toLowerCase().includes(kw)) ||
      (item.en_name && item.en_name.toLowerCase().includes(kw))
    )
  }
  if (filterYear.value) {
    data = data.filter(item => extractYear(item.tybh) === filterYear.value)
  }
  return data
})

// 分页
const paginatedData = computed(() => {
  if (!filteredData.value || filteredData.value.length === 0) return []
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return filteredData.value.slice(start, end)
})

const doSearch = () => {
  currentPage.value = 1
}

const resetSearch = () => {
  searchKeyword.value = ''
  filterYear.value = null
  currentPage.value = 1
}

const handleSizeChange = (size) => { pageSize.value = size; currentPage.value = 1 }
const handleCurrentChange = (page) => { currentPage.value = page }

const handleSelectionChange = (selection) => {
  tybh.value = selection.map(item => item.tybh)
}

const getTableData = async () => {
  try {
    const response = await fetch('http://127.0.0.1:5000/all_typhoon')
    const data = await response.json()
    if (data.code === 200) tableData.value = data.data
  } catch (e) {
    console.warn('Flask后端不可用，台风列表为空:', e)
    tableData.value = []
  }
}

onMounted(async () => {
  await getTableData()
  await nextTick()
  // 默认选中202411
  // if (tableData.value.length > 0) {
  //   const row = tableData.value.find(item => item.tybh === "202411")
  //   if (row) {
  //     table.value?.toggleRowSelection(row, true)
  //   }
  // }
})
</script>

<style scoped>
.TyphoonList {
  width: 520px;
  border: 3px solid;
  margin: 0 auto;
  padding: 12px;
  padding-bottom: 10px;
}
.search-panel {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-bottom: 8px;
}
.result-info {
  font-size: 13px;
  margin-bottom: 6px;
}
</style>
