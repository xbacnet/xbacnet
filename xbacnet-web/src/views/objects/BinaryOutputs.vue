<template>
  <div class="analog-inputs">
    <!-- Page Header -->
    <div class="page-header">
      <h1>{{ $t('navigation.binaryOutputs') }}</h1>
      <p>{{ $t('objects.subtitle') }}</p>
    </div>

    <!-- Action Buttons -->
    <div class="action-buttons">
      <el-button type="primary" @click="showCreateDialog">
        <el-icon><Plus /></el-icon>
        {{ $t('objects.add') }}
      </el-button>
      <el-button @click="loadData">
        <el-icon><Refresh /></el-icon>
        {{ $t('objects.refresh') }}
      </el-button>
    </div>

    <!-- Data Table -->
    <el-card class="data-table">
      <el-table
        :data="tableData"
        v-loading="loading"
        stripe
        border
        style="width: 100%"
      >
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="object_identifier" :label="$t('objects.objectIdentifier')" width="120" />
        <el-table-column prop="object_name" :label="$t('objects.objectName')" min-width="150" />
        <el-table-column prop="present_value" :label="$t('objects.presentValue')" width="120">
          <template #default="{ row }">
            <span class="value-display">{{ formatBinaryValue(row.present_value) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="description" :label="$t('objects.description')" min-width="160" show-overflow-tooltip />
        <el-table-column prop="polarity" :label="$t('objects.polarity')" width="120">
          <template #default="{ row }">
            {{ formatPolarity(row.polarity) }}
          </template>
        </el-table-column>
        <el-table-column prop="event_state" :label="$t('objects.eventState')" width="120">
          <template #default="{ row }">
            <el-tag :type="getEventStateType(row.event_state)">
              {{ eventStateLabel(row.event_state) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="out_of_service" :label="$t('objects.outOfService')" width="120">
          <template #default="{ row }">
            <el-tag :type="row.out_of_service ? 'danger' : 'success'">
              {{ row.out_of_service ? $t('common.yes') : $t('common.no') }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column :label="$t('common.actions')" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="editObject(row)">
              <el-icon><Edit /></el-icon>
              {{ $t('common.edit') }}
            </el-button>
            <el-button size="small" type="danger" @click="deleteObject(row)">
              <el-icon><Delete /></el-icon>
              {{ $t('common.delete') }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- Pagination -->
      <div class="pagination">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- Create/Edit Dialog -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="600px"
      @close="resetForm"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="140px"
      >
        <el-form-item :label="$t('objects.objectIdentifier')" prop="object_identifier">
          <el-input-number
            v-model="formData.object_identifier"
            :min="1"
            :max="999999"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item :label="$t('objects.objectName')" prop="object_name">
          <el-input v-model="formData.object_name" />
        </el-form-item>

        <el-form-item :label="$t('objects.presentValue')" prop="present_value">
          <el-select v-model="formData.present_value" style="width: 100%">
            <el-option :label="$t('common.active')" value="active" />
            <el-option :label="$t('common.inactive')" value="inactive" />
          </el-select>
        </el-form-item>

        <el-form-item :label="$t('objects.description')">
          <el-input v-model="formData.description" type="textarea" />
        </el-form-item>

        <el-form-item :label="$t('objects.statusFlags')" prop="status_flags">
          <el-input v-model="formData.status_flags" maxlength="4" />
        </el-form-item>

        <el-form-item :label="$t('objects.eventState')" prop="event_state">
          <el-select v-model="formData.event_state" style="width: 100%">
            <el-option :label="$t('states.normal')" value="normal" />
            <el-option :label="$t('states.fault')" value="fault" />
            <el-option :label="$t('states.offNormal')" value="offnormal" />
          </el-select>
        </el-form-item>

        <el-form-item :label="$t('objects.outOfService')" prop="out_of_service">
          <el-switch v-model="formData.out_of_service" />
        </el-form-item>

        <el-form-item :label="$t('objects.polarity')" prop="polarity">
          <el-select v-model="formData.polarity" style="width: 100%">
            <el-option :label="$t('states.normal')" value="normal" />
            <el-option :label="$t('states.reverse')" value="reverse" />
          </el-select>
        </el-form-item>

        <el-form-item :label="$t('objects.relinquishDefault')" prop="relinquish_default">
          <el-select v-model="formData.relinquish_default" style="width: 100%">
            <el-option :label="$t('common.active')" value="active" />
            <el-option :label="$t('common.inactive')" value="inactive" />
          </el-select>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting">
          {{ isEdit ? $t('common.update') : $t('common.create') }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { apiService } from '@/services/api'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useI18n } from 'vue-i18n'

// Reactive data
const loading = ref(false)
const submitting = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const tableData = ref([])
const formRef = ref()
const { t } = useI18n()

// Form data
const formData = reactive({
    object_identifier: null,
    object_name: '',
    present_value: 'inactive',
    description: '',
    status_flags: '0000',
    event_state: 'normal',
    out_of_service: false,
    polarity: 'normal',
    relinquish_default: 'inactive',
  })

// Form validation rules
const formRules = computed(() => ({
  object_identifier: [
    { required: true, message: t('objects.required'), trigger: 'blur' }
  ],
  object_name: [
    { required: true, message: t('objects.required'), trigger: 'blur' }
  ],
  present_value: [
    { required: true, message: t('objects.required'), trigger: 'blur' }
  ],
  status_flags: [
    { required: true, message: t('objects.required'), trigger: 'blur' },
    { pattern: /^[01]{4}$/, message: t('objects.statusFlagsRule'), trigger: 'blur' }
  ],
  event_state: [
    { required: true, message: t('objects.required'), trigger: 'change' }
  ],
  out_of_service: [
    { required: true, message: t('objects.required'), trigger: 'change' }
  ],
  polarity: [
    { required: true, message: t('objects.required'), trigger: 'change' }
  ],
  relinquish_default: [
    { required: true, message: t('objects.required'), trigger: 'change' }
  ],
}))

// Computed
const dialogTitle = computed(() => {
  return isEdit.value ? t('objects.edit') : t('objects.add')
})

// Methods
async function loadData() {
  loading.value = true
  try {
    const response = await apiService.getBinaryOutputs({
      page: currentPage.value,
      page_size: pageSize.value
    })

    tableData.value = response.data
    total.value = response.pagination.total
  } catch (error) {
    console.error('Failed to load analog inputs:', error)
    ElMessage.error(t('messages.loadFailed'))
  } finally {
    loading.value = false
  }
}

function showCreateDialog() {
  isEdit.value = false
  resetForm()
  dialogVisible.value = true
}

function editObject(row) {
  isEdit.value = true
  Object.assign(formData, row)
  if (Array.isArray(formData.state_text)) {
    formData.state_text = formData.state_text.join(';')
  }
  dialogVisible.value = true
}

function buildPayload() {
  const payload = { ...formData }
  delete payload.id
  if (!payload.description) {
    delete payload.description
  }
  if (typeof payload.state_text === 'string') {
    const parts = payload.state_text.split(';').map(item => item.trim()).filter(Boolean)
    if (parts.length) {
      payload.state_text = parts
    } else {
      delete payload.state_text
    }
  }
  return payload
}

async function deleteObject(row) {
  try {
    await ElMessageBox.confirm(
      t('objects.confirmDeleteNamed', { name: row.object_name }),
      t('objects.confirmDeleteTitle'),
      {
        confirmButtonText: t('common.delete'),
        cancelButtonText: t('common.cancel'),
        type: 'warning'
      }
    )

    await apiService.deleteBinaryOutput(row.id)
    ElMessage.success(t('messages.deleteSuccess'))
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to delete analog input:', error)
      ElMessage.error(t('messages.deleteFailed'))
    }
  }
}

async function submitForm() {
  if (!formRef.value) return

  try {
    const valid = await formRef.value.validate()
    if (!valid) return

    submitting.value = true

    if (isEdit.value) {
      await apiService.updateBinaryOutput(formData.id, buildPayload())
      ElMessage.success(t('messages.saveSuccess'))
    } else {
      await apiService.createBinaryOutput(buildPayload())
      ElMessage.success(t('messages.saveSuccess'))
    }

    dialogVisible.value = false
    loadData()
  } catch (error) {
    console.error('Failed to save analog input:', error)
    ElMessage.error(t('messages.saveFailed'))
  } finally {
    submitting.value = false
  }
}

function resetForm() {
  if (formRef.value) {
    formRef.value.resetFields()
  }

  Object.assign(formData, {
  object_identifier: null,
  object_name: '',
  present_value: 'inactive',
  description: '',
  status_flags: '0000',
  event_state: 'normal',
  out_of_service: false,
  polarity: 'normal',
  relinquish_default: 'inactive',
})
}

function handleSizeChange(newSize) {
  pageSize.value = newSize
  currentPage.value = 1
  loadData()
}

function handleCurrentChange(newPage) {
  currentPage.value = newPage
  loadData()
}

function formatBinaryValue(value) {
  if (value === 'active') return t('common.active')
  if (value === 'inactive') return t('common.inactive')
  return value
}

function formatPolarity(value) {
  if (value === 'reverse') return t('states.reverse')
  if (value === 'normal') return t('states.normal')
  return value
}

function eventStateLabel(state) {
  const keyMap = {
    normal: 'normal',
    fault: 'fault',
    offnormal: 'offNormal',
    highLimit: 'highLimit',
    lowLimit: 'lowLimit'
  }
  const key = keyMap[state]
  return key ? t('states.' + key) : state
}

function getEventStateType(state) {
  const typeMap = {
    'normal': 'success',
    'fault': 'danger',
    'offnormal': 'warning',
    'highLimit': 'warning',
    'lowLimit': 'warning'
  }
  return typeMap[state] || 'info'
}

// Lifecycle
onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
.analog-inputs {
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

  .action-buttons {
    margin-bottom: 20px;
  }

  .data-table {
    .value-display {
      font-weight: 500;
      color: var(--primary-color);
    }

    .pagination {
      margin-top: 20px;
      display: flex;
      justify-content: center;
    }
  }
}
</style>
