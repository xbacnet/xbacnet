<template>
  <div class="dashboard">
    <!-- Page Header -->
    <div class="page-header">
      <h1>{{ $t('dashboard.title') }}</h1>
      <p>{{ $t('dashboard.subtitle') }}</p>
    </div>
    
    <!-- Statistics Cards -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="6" v-for="stat in stats" :key="stat.key">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon" :style="{ color: stat.color }">
              <el-icon :size="32">
                <component :is="stat.icon" />
              </el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stat.value }}</div>
              <div class="stat-label">{{ stat.label }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- Charts Row -->
    <el-row :gutter="20" class="charts-row">
      <el-col :xs="24" :md="12">
        <el-card class="chart-card">
          <template #header>
            <div class="card-header">
              <span>{{ $t('dashboard.objectDistribution') }}</span>
            </div>
          </template>
          <div class="chart-container">
            <v-chart :option="objectDistributionChart" autoresize />
          </div>
        </el-card>
      </el-col>
      
      <el-col :xs="24" :md="12">
        <el-card class="chart-card">
          <template #header>
            <div class="card-header">
              <span>{{ $t('dashboard.systemStatus') }}</span>
            </div>
          </template>
          <div class="chart-container">
            <v-chart :option="systemStatusChart" autoresize />
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- Recent Activity -->
    <el-row :gutter="20">
      <el-col :span="24">
        <el-card class="activity-card">
          <template #header>
            <div class="card-header">
              <span>{{ $t('dashboard.recentActivity') }}</span>
              <el-button type="text" @click="refreshActivity">
                <el-icon><Refresh /></el-icon>
                {{ $t('common.refresh') }}
              </el-button>
            </div>
          </template>
          <el-table :data="recentActivity" style="width: 100%" :empty-text="$t('table.noData')">
            <el-table-column prop="time" :label="$t('dashboard.time')" width="180">
              <template #default="{ row }">
                {{ formatTime(row.time) }}
              </template>
            </el-table-column>
            <el-table-column prop="type" :label="$t('dashboard.activityType')" width="120">
              <template #default="{ row }">
                <el-tag :type="getActivityTagType(row.type)">
                  {{ activityTypeLabel(row.type) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column :label="$t('objects.description')" min-width="160" show-overflow-tooltip>
              <template #default="{ row }">
                {{ activityDescription(row) }}
              </template>
            </el-table-column>
            <el-table-column prop="user" :label="$t('dashboard.activityUser')" width="120" />
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { PieChart, BarChart } from 'echarts/charts'
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent
} from 'echarts/components'
import VChart, { THEME_KEY } from 'vue-echarts'
import { apiService } from '@/services/api'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'

// Register ECharts components
use([
  CanvasRenderer,
  PieChart,
  BarChart,
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent
])

// Reactive data
const { t, locale } = useI18n()

const stats = ref([])
const recentActivity = ref([])
const systemStats = ref({})

const objectTypeLabels = {
  analog_input: 'navigation.analogInputs',
  analog_output: 'navigation.analogOutputs',
  analog_value: 'navigation.analogValues',
  binary_input: 'navigation.binaryInputs',
  binary_output: 'navigation.binaryOutputs',
  binary_value: 'navigation.binaryValues',
  multi_state_input: 'navigation.multistateInputs',
  multi_state_output: 'navigation.multistateOutputs',
  multi_state_value: 'navigation.multistateValues',
  user: 'navigation.users'
}

// Computed charts
const objectDistributionChart = computed(() => {
  if (!systemStats.value.object_counts) return {}
  
  const data = Object.entries(systemStats.value.object_counts).map(([key, value]) => ({
    name: objectTypeLabels[key] ? t(objectTypeLabels[key]) : key,
    value: value
  }))
  
  return {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)'
    },
    color: ['#c8922a', '#8b939c', '#7d9a6a', '#b85c4a', '#6e8b9a', '#a89070', '#5f6b66', '#d7c4a3', '#4e5964', '#c5c9ce'],
    legend: {
      type: 'scroll',
      orient: 'horizontal',
      bottom: 0,
      left: 'center',
      textStyle: { color: '#9aa1a9' }
    },
    series: [
      {
        name: t('dashboard.objectDistribution'),
        type: 'pie',
        radius: ['38%', '62%'],
        center: ['50%', '42%'],
        avoidLabelOverlap: true,
        label: { show: false },
        labelLine: { show: false },
        data: data,
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.5)'
          }
        }
      }
    ]
  }
})

const systemStatusChart = computed(() => {
  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'shadow'
      }
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: [
        t('dashboard.active'),
        t('dashboard.inactive'),
        t('dashboard.fault'),
        t('dashboard.maintenance')
      ],
      axisLabel: { color: '#9aa1a9' },
      axisLine: { lineStyle: { color: '#3e444c' } }
    },
    yAxis: {
      type: 'value',
      axisLabel: { color: '#9aa1a9' },
      splitLine: { lineStyle: { color: '#343a40' } }
    },
    series: [
      {
        name: t('dashboard.totalObjects'),
        type: 'bar',
        data: [
          Number(systemStats.value.status_counts?.active || 0),
          Number(systemStats.value.status_counts?.inactive || 0),
          Number(systemStats.value.status_counts?.fault || 0),
          Number(systemStats.value.status_counts?.maintenance || 0)
        ],
        itemStyle: {
          color: '#c8922a'
        }
      }
    ]
  }
})

// Methods
async function loadStats() {
  try {
    const response = await apiService.getStats()
    systemStats.value = response
    
    // Update stats cards
    stats.value = [
      {
        key: 'total_objects',
        label: t('dashboard.totalObjects'),
        value: Object.values(response.object_counts || {}).reduce((a, b) => a + b, 0),
        icon: 'Grid',
        color: '#c8922a'
      },
      {
        key: 'users',
        label: t('dashboard.users'),
        value: response.object_counts?.user || 0,
        icon: 'User',
        color: '#8b939c'
      },
      {
        key: 'analog_objects',
        label: t('navigation.analogObjects'),
        value: (response.object_counts?.analog_input || 0) + 
               (response.object_counts?.analog_output || 0) + 
               (response.object_counts?.analog_value || 0),
        icon: 'TrendCharts',
        color: '#a89070'
      },
      {
        key: 'binary_objects',
        label: t('navigation.binaryObjects'),
        value: (response.object_counts?.binary_input || 0) + 
               (response.object_counts?.binary_output || 0) + 
               (response.object_counts?.binary_value || 0),
        icon: 'Switch',
        color: '#b85c4a'
      }
    ]
  } catch (error) {
    console.error('Failed to load stats:', error)
    ElMessage.error(t('dashboard.statsLoadFailed'))
  }
}

async function loadRecentActivity() {
  try {
    const response = await apiService.getLogs({ limit: 20 })
    recentActivity.value = response.data || []
    return true
  } catch (error) {
    console.error('Failed to load activity:', error)
    recentActivity.value = []
    return false
  }
}

async function refreshActivity() {
  const loaded = await loadRecentActivity()
  if (loaded) {
    ElMessage.success(t('dashboard.refreshed'))
  }
}

function activityTypeLabel(type) {
  const keyMap = {
    CREATE: 'dashboard.typeCreate',
    UPDATE: 'dashboard.typeUpdate',
    DELETE: 'dashboard.typeDelete',
    LOGIN: 'dashboard.typeLogin',
    LOGOUT: 'dashboard.typeLogout'
  }
  return keyMap[type] ? t(keyMap[type]) : type
}

function activityDescription(row) {
  const descriptionKey = {
    CREATE: 'dashboard.activityCreated',
    UPDATE: 'dashboard.activityUpdated',
    DELETE: 'dashboard.activityDeleted',
    LOGIN: 'dashboard.activityLogin',
    LOGOUT: 'dashboard.activityLogout'
  }[row.type]
  if (!descriptionKey) {
    return row.description || ''
  }
  const typeLabel = objectTypeLabels[row.object_type]
    ? t(objectTypeLabels[row.object_type])
    : (row.object_type || '')
  return t(descriptionKey, { type: typeLabel, name: row.object_name || '' })
}

function formatTime(time) {
  return dayjs(time).format('YYYY-MM-DD HH:mm:ss')
}

function getActivityTagType(type) {
  const typeMap = {
    'CREATE': 'success',
    'UPDATE': 'warning',
    'DELETE': 'danger',
    'LOGIN': 'info',
    'LOGOUT': 'info'
  }
  return typeMap[type] || 'info'
}

// Lifecycle
watch(locale, () => {
  if (systemStats.value.object_counts) {
    loadStats()
  }
})

onMounted(() => {
  loadStats()
  loadRecentActivity()
  
  // Refresh stats every 30 seconds
  setInterval(loadStats, 30000)
})
</script>

<style lang="scss" scoped>
.dashboard {
  .page-header {
    margin-bottom: 20px;
    
    h1 {
      color: var(--text-primary);
      font-size: 24px;
      font-weight: 600;
      margin-bottom: 5px;
    }
    
    p {
      color: var(--text-secondary);
      font-size: 14px;
    }
  }
  
  .stats-row {
    margin-bottom: 20px;
  }
  
  .stat-card {
    height: 100px;
    
    .stat-content {
      display: flex;
      align-items: center;
      height: 100%;
      
      .stat-icon {
        margin-right: 15px;
      }
      
      .stat-info {
        flex: 1;
        
        .stat-value {
          font-size: 24px;
          font-weight: bold;
          color: var(--text-primary);
          line-height: 1;
        }
        
        .stat-label {
          font-size: 14px;
          color: var(--text-secondary);
          margin-top: 5px;
        }
      }
    }
  }
  
  .charts-row {
    margin-bottom: 20px;
  }
  
  .chart-card,
  .activity-card {
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-weight: 600;
      color: var(--text-primary);
    }
    
    .chart-container {
      height: 340px;
      min-width: 0;
    }
  }
}
</style>
