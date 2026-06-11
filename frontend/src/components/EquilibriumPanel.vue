<template>
  <div class="equilibrium-panel">
    <el-card>
      <template #header>
        <span>化学平衡计算 (ICE表法)</span>
      </template>

      <el-form @submit.prevent="handleCalc" label-width="140px">
        <el-form-item label="平衡方程式">
          <el-input
            v-model="equation"
            placeholder="例: N2 + 3H2 <-> 2NH3"
            size="large"
          />
          <div class="hint">使用 &lt;-&gt; 表示可逆反应</div>
        </el-form-item>

        <el-form-item label="初始浓度 (mol/L)">
          <div class="conc-inputs">
            <div v-for="(item, index) in concentrations" :key="index" class="conc-row">
              <el-input v-model="item.species" placeholder="物种" style="width: 120px" />
              <el-input-number v-model="item.value" :min="0" :precision="4" :step="0.1" />
              <el-button @click="removeConc(index)" type="danger" :icon="''" size="small" text>
                删除
              </el-button>
            </div>
            <el-button @click="addConc" type="primary" size="small" plain>
              + 添加物种
            </el-button>
          </div>
        </el-form-item>

        <el-form-item label="平衡常数 Kc">
          <el-input-number v-model="kc" :min="0" :precision="6" :step="0.1" />
        </el-form-item>

        <el-form-item label="温度 (K)">
          <el-input-number v-model="temperature" :min="100" :max="5000" :step="10" />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleCalc" :loading="loading">
            计算平衡
          </el-button>
        </el-form-item>
      </el-form>

      <div v-if="result" class="result-section">
        <el-divider />

        <el-alert
          v-if="!result.success"
          type="error"
          :title="result.error"
          :closable="false"
          show-icon
        />

        <div v-else class="eq-results">
          <h4>ICE 表:</h4>
          <IceTable :ice-table="result.ice_table" />

          <h4 style="margin-top: 20px">平衡浓度:</h4>
          <el-descriptions :column="3" border>
            <el-descriptions-item
              v-for="(conc, species) in result.equilibrium_concentrations"
              :key="species"
              :label="species"
            >
              {{ conc.toFixed(4) }} mol/L
            </el-descriptions-item>
          </el-descriptions>

          <h4 style="margin-top: 20px">转化率:</h4>
          <el-descriptions :column="3" border>
            <el-descriptions-item
              v-for="(rate, species) in result.conversion_rate"
              :key="species"
              :label="species"
            >
              {{ (rate * 100).toFixed(1) }}%
            </el-descriptions-item>
          </el-descriptions>

          <div v-if="result.steps && result.steps.length" style="margin-top: 20px">
            <h4>求解过程:</h4>
            <StepDisplay :steps="result.steps" />
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { calculateEquilibrium } from '../api'
import IceTable from './IceTable.vue'
import StepDisplay from './StepDisplay.vue'

const equation = ref('')
const concentrations = ref([
  { species: 'N2', value: 1.0 },
  { species: 'H2', value: 3.0 },
  { species: 'NH3', value: 0.0 },
])
const kc = ref(0.5)
const temperature = ref(298.15)
const result = ref(null)
const loading = ref(false)

function addConc() {
  concentrations.value.push({ species: '', value: 0.0 })
}

function removeConc(index) {
  concentrations.value.splice(index, 1)
}

async function handleCalc() {
  if (!equation.value.trim()) return
  loading.value = true
  result.value = null

  const initialConc = {}
  for (const item of concentrations.value) {
    if (item.species.trim()) {
      initialConc[item.species.trim()] = item.value
    }
  }

  try {
    const res = await calculateEquilibrium(equation.value, initialConc, kc.value, temperature.value)
    result.value = res.data
  } catch (e) {
    result.value = { success: false, error: '请求失败: ' + (e.message || '网络错误') }
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.equilibrium-panel {
  max-width: 900px;
  margin: 0 auto;
}
.result-section {
  margin-top: 16px;
}
.eq-results {
  margin-top: 16px;
}
.conc-inputs {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.conc-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.hint {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}
</style>
