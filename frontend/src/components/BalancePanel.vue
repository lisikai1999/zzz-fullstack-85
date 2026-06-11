<template>
  <div class="balance-panel">
    <el-card>
      <template #header>
        <span>化学方程式配平</span>
      </template>

      <el-form @submit.prevent="handleBalance">
        <el-form-item label="输入化学方程式">
          <el-input
            v-model="equation"
            placeholder="例: H2 + O2 -> H2O 或 Fe2+ + MnO4- + H+ -> Fe3+ + Mn2+ + H2O"
            size="large"
            clearable
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleBalance" :loading="loading">
            配平方程式
          </el-button>
        </el-form-item>
      </el-form>

      <div v-if="result" class="result-section">
        <el-divider />

        <el-alert
          v-if="result.success"
          type="success"
          :closable="false"
          show-icon
        >
          <template #title>
            <span>配平成功</span>
            <span v-if="result.is_ionic"> (离子方程式)</span>
          </template>
        </el-alert>

        <el-alert
          v-else
          type="error"
          :title="result.error"
          :closable="false"
          show-icon
        >
          <template #default v-if="result.detail">
            <pre class="error-detail">{{ result.detail }}</pre>
          </template>
        </el-alert>

        <div v-if="result.success" class="balanced-equation">
          <h4>配平结果:</h4>
          <div class="katex-display">
            <KatexRenderer :latex="balancedLatex" :display-mode="true" />
          </div>
          <p class="coefficients">
            系数: {{ result.coefficients.join(', ') }}
          </p>
        </div>

        <div v-if="result.steps && result.steps.length">
          <h4>配平过程:</h4>
          <StepDisplay :steps="result.steps" />
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { balanceEquation } from '../api'
import { chemToLatex } from '../utils/katex-helpers'
import KatexRenderer from './KatexRenderer.vue'
import StepDisplay from './StepDisplay.vue'

const equation = ref('')
const result = ref(null)
const loading = ref(false)

const balancedLatex = computed(() => {
  if (!result.value || !result.value.balanced) return ''
  return chemToLatex(result.value.balanced)
})

async function handleBalance() {
  if (!equation.value.trim()) return
  loading.value = true
  result.value = null
  try {
    const res = await balanceEquation(equation.value)
    result.value = res.data
  } catch (e) {
    result.value = { success: false, error: '请求失败: ' + (e.message || '网络错误') }
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.balance-panel {
  max-width: 900px;
  margin: 0 auto;
}
.result-section {
  margin-top: 16px;
}
.balanced-equation {
  margin: 16px 0;
}
.katex-display {
  padding: 16px;
  background: #f0f9ff;
  border-radius: 8px;
  text-align: center;
  font-size: 1.3em;
}
.coefficients {
  color: #606266;
  font-size: 14px;
  margin-top: 8px;
}
.error-detail {
  white-space: pre-wrap;
  font-size: 14px;
  line-height: 1.8;
  margin: 8px 0 0;
  color: #606266;
}
</style>
