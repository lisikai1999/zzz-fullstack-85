<template>
  <div class="thermo-panel">
    <el-card>
      <template #header>
        <span>反应热力学计算</span>
      </template>

      <el-form @submit.prevent="handleCalc" label-width="120px">
        <el-form-item label="化学方程式">
          <el-input
            v-model="equation"
            placeholder="例: CH4(g) + 2O2(g) -> CO2(g) + 2H2O(l)"
            size="large"
          />
        </el-form-item>

        <el-form-item label="计算方法">
          <el-radio-group v-model="method">
            <el-radio value="formation_enthalpy">标准生成焓法</el-radio>
            <el-radio value="bond_energy">键能估算法</el-radio>
          </el-radio-group>
        </el-form-item>

        <template v-if="method === 'bond_energy'">
          <el-form-item label="断裂的键">
            <div class="bond-inputs">
              <div v-for="(item, idx) in bondsBroken" :key="'b'+idx" class="bond-row">
                <el-select v-model="item.bond" placeholder="键类型" filterable style="width: 140px">
                  <el-option v-for="b in availableBonds" :key="b" :label="b" :value="b" />
                </el-select>
                <el-input-number v-model="item.count" :min="1" :max="20" />
                <el-button @click="bondsBroken.splice(idx, 1)" type="danger" size="small" text>删除</el-button>
              </div>
              <el-button @click="bondsBroken.push({bond:'', count:1})" type="primary" size="small" plain>+ 添加断裂键</el-button>
            </div>
          </el-form-item>

          <el-form-item label="形成的键">
            <div class="bond-inputs">
              <div v-for="(item, idx) in bondsFormed" :key="'f'+idx" class="bond-row">
                <el-select v-model="item.bond" placeholder="键类型" filterable style="width: 140px">
                  <el-option v-for="b in availableBonds" :key="b" :label="b" :value="b" />
                </el-select>
                <el-input-number v-model="item.count" :min="1" :max="20" />
                <el-button @click="bondsFormed.splice(idx, 1)" type="danger" size="small" text>删除</el-button>
              </div>
              <el-button @click="bondsFormed.push({bond:'', count:1})" type="primary" size="small" plain>+ 添加形成键</el-button>
            </div>
          </el-form-item>
        </template>

        <el-form-item label="温度 (K)">
          <el-input-number v-model="temperature" :min="100" :max="5000" :step="10" />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleCalc" :loading="loading">
            计算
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

        <div v-else class="thermo-results">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="ΔH (反应焓)">
              <span :class="{ negative: result.delta_h < 0, positive: result.delta_h > 0 }">
                {{ result.delta_h != null ? result.delta_h + ' kJ/mol' : '无数据' }}
              </span>
              <el-tag v-if="result.delta_h != null" :type="result.delta_h < 0 ? 'danger' : 'warning'" size="small" style="margin-left: 8px">
                {{ result.delta_h < 0 ? '放热反应' : '吸热反应' }}
              </el-tag>
            </el-descriptions-item>

            <el-descriptions-item label="ΔS (熵变)">
              {{ result.delta_s != null ? result.delta_s + ' J/(mol·K)' : '键能法无法计算' }}
            </el-descriptions-item>

            <el-descriptions-item label="ΔG (吉布斯自由能)">
              <span :class="{ negative: result.delta_g < 0, positive: result.delta_g > 0 }">
                {{ result.delta_g != null ? result.delta_g + ' kJ/mol' : '无数据' }}
              </span>
            </el-descriptions-item>

            <el-descriptions-item label="自发性判断">
              <el-tag v-if="result.spontaneous === true" type="success">可自发进行</el-tag>
              <el-tag v-else-if="result.spontaneous === false" type="info">不能自发进行</el-tag>
              <span v-else>见计算过程中的分析</span>
            </el-descriptions-item>
          </el-descriptions>

          <div v-if="result.steps && result.steps.length" style="margin-top: 20px">
            <h4>计算过程:</h4>
            <StepDisplay :steps="result.steps" />
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { calculateThermo } from '../api'
import StepDisplay from './StepDisplay.vue'

const equation = ref('')
const method = ref('formation_enthalpy')
const temperature = ref(298.15)
const result = ref(null)
const loading = ref(false)

const bondsBroken = ref([
  { bond: 'C-H', count: 4 },
  { bond: 'O=O', count: 2 },
])
const bondsFormed = ref([
  { bond: 'C=O', count: 2 },
  { bond: 'O-H', count: 4 },
])

const availableBonds = ref([
  'H-H', 'C-H', 'C-C', 'C=C', 'C≡C', 'C-O', 'C=O', 'C-N', 'C=N', 'C≡N',
  'C-F', 'C-Cl', 'C-Br', 'C-I', 'O-H', 'O-O', 'O=O', 'N-H', 'N-N', 'N=N',
  'N≡N', 'N-O', 'N=O', 'H-F', 'H-Cl', 'H-Br', 'H-I', 'F-F', 'Cl-Cl',
  'Br-Br', 'I-I', 'S-H', 'S=O', 'S-S', 'P-H', 'P-Cl', 'Si-O', 'Si-H',
])

async function handleCalc() {
  if (!equation.value.trim()) return
  loading.value = true
  result.value = null

  const payload = {
    equation: equation.value,
    method: method.value,
    temperature: temperature.value,
  }

  if (method.value === 'bond_energy') {
    const broken = {}
    for (const item of bondsBroken.value) {
      if (item.bond) broken[item.bond] = item.count
    }
    const formed = {}
    for (const item of bondsFormed.value) {
      if (item.bond) formed[item.bond] = item.count
    }
    payload.bonds_broken = broken
    payload.bonds_formed = formed
  }

  try {
    const res = await calculateThermo(
      payload.equation, payload.method, payload.temperature,
      payload.bonds_broken, payload.bonds_formed
    )
    result.value = res.data
  } catch (e) {
    result.value = { success: false, error: '请求失败: ' + (e.message || '网络错误') }
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.thermo-panel {
  max-width: 900px;
  margin: 0 auto;
}
.result-section {
  margin-top: 16px;
}
.thermo-results {
  margin-top: 16px;
}
.negative {
  color: #f56c6c;
  font-weight: bold;
}
.positive {
  color: #e6a23c;
  font-weight: bold;
}
.bond-inputs {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.bond-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>
