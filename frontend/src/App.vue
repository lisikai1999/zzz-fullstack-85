<template>
  <div class="app-container">
    <el-header class="app-header">
      <h1>化学教学工具</h1>
      <p>方程式配平 · 热力学计算 · 化学平衡</p>
    </el-header>

    <el-main>
      <el-tabs v-model="activeTab" type="card" class="main-tabs">
        <el-tab-pane label="方程式配平" name="balance">
          <BalancePanel />
        </el-tab-pane>
        <el-tab-pane label="热力学计算" name="thermo">
          <ThermoPanel />
        </el-tab-pane>
        <el-tab-pane label="化学平衡" name="equilibrium">
          <EquilibriumPanel />
        </el-tab-pane>
      </el-tabs>
    </el-main>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import BalancePanel from './components/BalancePanel.vue'
import ThermoPanel from './components/ThermoPanel.vue'
import EquilibriumPanel from './components/EquilibriumPanel.vue'

const activeTab = ref('balance')
</script>

<style>
body {
  margin: 0;
  background: #f5f5f5;
}

.app-container {
  min-height: 100vh;
}

.app-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  text-align: center;
  padding: 24px 20px;
}

.app-header h1 {
  margin: 0;
  font-size: 28px;
}

.app-header p {
  margin: 8px 0 0;
  opacity: 0.85;
  font-size: 14px;
}

.main-tabs {
  max-width: 960px;
  margin: 24px auto;
  padding: 0 20px;
}

.el-tabs__content {
  padding-top: 20px;
}
</style>
