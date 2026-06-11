<template>
  <div class="step-display">
    <el-collapse v-model="activeNames">
      <el-collapse-item
        v-for="step in steps"
        :key="step.step"
        :title="`步骤 ${step.step}: ${step.title}`"
        :name="step.step"
      >
        <pre class="step-content">{{ step.content }}</pre>
      </el-collapse-item>
    </el-collapse>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  steps: { type: Array, default: () => [] }
})

const activeNames = ref([])

watch(() => props.steps, (newSteps) => {
  activeNames.value = newSteps.map(s => s.step)
}, { immediate: true })
</script>

<style scoped>
.step-display {
  margin-top: 16px;
}
.step-content {
  white-space: pre-wrap;
  font-family: 'Courier New', monospace;
  font-size: 14px;
  line-height: 1.6;
  background: #f5f7fa;
  padding: 12px;
  border-radius: 4px;
  margin: 0;
}
</style>
