<template>
  <div class="ice-table-container">
    <el-table :data="tableData" border stripe>
      <el-table-column prop="label" label="阶段" width="100" fixed />
      <el-table-column
        v-for="(header, idx) in headers"
        :key="idx"
        :prop="'col' + idx"
        :label="header"
        align="center"
      />
    </el-table>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  iceTable: { type: Object, default: null }
})

const headers = computed(() => {
  if (!props.iceTable) return []
  return props.iceTable.headers.slice(1)
})

const tableData = computed(() => {
  if (!props.iceTable) return []
  const rows = []

  const initRow = { label: '初始 (I)' }
  props.iceTable.initial.forEach((v, i) => {
    initRow['col' + i] = typeof v === 'number' ? v.toFixed(4) : v
  })
  rows.push(initRow)

  const changeRow = { label: '变化 (C)' }
  props.iceTable.change.forEach((v, i) => {
    changeRow['col' + i] = v
  })
  rows.push(changeRow)

  const eqRow = { label: '平衡 (E)' }
  props.iceTable.equilibrium.forEach((v, i) => {
    eqRow['col' + i] = v
  })
  rows.push(eqRow)

  return rows
})
</script>

<style scoped>
.ice-table-container {
  margin-top: 16px;
}
</style>
