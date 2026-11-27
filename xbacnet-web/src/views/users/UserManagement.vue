<template>
  <div class="user-management">
    <!-- Page Header -->
    <div class="page-header">
      <h1>{{ $t('navigation.users') }}</h1>
      <p>{{ $t('users.subtitle') }}</p>
    </div>
    
    <!-- Action Buttons -->
    <div class="action-buttons">
      <el-button type="primary" @click="showCreateDialog">
        <el-icon><Plus /></el-icon>
        {{ $t('users.add') }}
      </el-button>
      <el-button @click="loadData">
        <el-icon><Refresh /></el-icon>
        {{ $t('common.refresh') }}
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
        <el-table-column prop="name" :label="$t('users.username')" width="150" />
        <el-table-column prop="display_name" :label="$t('users.displayName')" width="150" />
        <el-table-column prop="email" :label="$t('users.email')" min-width="200" />
        <el-table-column prop="is_admin" :label="$t('users.admin')" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_admin ? 'danger' : 'success'">
              {{ row.is_admin ? $t('common.yes') : $t('common.no') }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="uuid" label="UUID" min-width="250" show-overflow-tooltip />
        <el-table-column :label="$t('common.actions')" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="editUser(row)">
              <el-icon><Edit /></el-icon>
              {{ $t('common.edit') }}
            </el-button>
            <el-button size="small" type="danger" @click="deleteUser(row)">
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
        label-width="120px"
      >
        <el-form-item :label="$t('users.username')" prop="name">
          <el-input 
            v-model="formData.name" 
            :disabled="isEdit"
            :placeholder="$t('users.enterUsername')"
          />
        </el-form-item>
        
        <el-form-item :label="$t('users.displayName')" prop="display_name">
          <el-input v-model="formData.display_name" :placeholder="$t('users.enterDisplayName')" />
        </el-form-item>
        
        <el-form-item :label="$t('users.email')" prop="email">
          <el-input v-model="formData.email" type="email" :placeholder="$t('users.enterEmail')" />
        </el-form-item>
        
        <el-form-item :label="$t('users.password')" prop="password" v-if="!isEdit">
          <el-input 
            v-model="formData.password" 
            type="password" 
            :placeholder="$t('users.enterPassword')"
            show-password
          />
        </el-form-item>
        
        <el-form-item :label="$t('users.newPassword')" prop="new_password" v-if="isEdit">
          <el-input 
            v-model="formData.new_password" 
            type="password" 
            :placeholder="$t('users.keepPassword')"
            show-password
          />
        </el-form-item>
        
        <el-form-item :label="$t('users.admin')" prop="is_admin">
          <el-switch v-model="formData.is_admin" />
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
import { useI18n } from 'vue-i18n'
import { apiService } from '@/services/api'
import { ElMessage, ElMessageBox } from 'element-plus'

const { t } = useI18n()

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
const editingId = ref(null)

// Form data
const formData = reactive({
  name: '',
  display_name: '',
  email: '',
  password: '',
  new_password: '',
  is_admin: false
})

// Form validation rules
const formRules = computed(() => {
  const rules = {
    name: [
      { required: true, message: t('users.usernameRequired'), trigger: 'blur' },
      { min: 3, max: 128, message: t('users.usernameLength'), trigger: 'blur' }
    ],
    display_name: [
      { required: true, message: t('users.displayNameRequired'), trigger: 'blur' },
      { min: 1, max: 128, message: t('users.displayNameLength'), trigger: 'blur' }
    ],
    email: [
      { required: true, message: t('users.emailRequired'), trigger: 'blur' },
      { type: 'email', message: t('users.emailInvalid'), trigger: 'blur' }
    ]
  }
  if (!isEdit.value) {
    rules.password = [
      { required: true, message: t('users.passwordRequired'), trigger: 'blur' },
      { min: 6, max: 128, message: t('users.passwordLength'), trigger: 'blur' }
    ]
  }
  return rules
})

// Computed
const dialogTitle = computed(() => {
  return isEdit.value ? t('users.edit') : t('users.add')
})

// Methods
async function loadData() {
  loading.value = true
  try {
    const response = await apiService.getUsers({
      page: currentPage.value,
      page_size: pageSize.value
    })
    
    tableData.value = response.data
    total.value = response.pagination.total
  } catch (error) {
    console.error('Failed to load users:', error)
    ElMessage.error(t('messages.loadFailed'))
  } finally {
    loading.value = false
  }
}

function showCreateDialog() {
  isEdit.value = false
  editingId.value = null
  resetForm()
  dialogVisible.value = true
}

function editUser(row) {
  isEdit.value = true
  editingId.value = row.id
  Object.assign(formData, {
    name: row.name,
    display_name: row.display_name,
    email: row.email,
    is_admin: row.is_admin,
    password: '',
    new_password: ''
  })
  dialogVisible.value = true
}

async function deleteUser(row) {
  try {
    await ElMessageBox.confirm(
      t('users.confirmDeleteNamed', { name: row.display_name }),
      t('users.confirmDeleteTitle'),
      {
        confirmButtonText: t('common.delete'),
        cancelButtonText: t('common.cancel'),
        type: 'warning'
      }
    )
    
    await apiService.deleteUser(row.id)
    ElMessage.success(t('messages.deleteSuccess'))
    loadData()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to delete user:', error)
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
    
    const submitData = { ...formData }
    
    if (isEdit.value) {
      // Remove password fields if not changing password
      if (!submitData.new_password) {
        delete submitData.password
        delete submitData.new_password
      } else {
        submitData.password = submitData.new_password
        delete submitData.new_password
      }
      
      await apiService.updateUser(editingId.value, submitData)
      ElMessage.success(t('messages.saveSuccess'))
    } else {
      await apiService.createUser(submitData)
      ElMessage.success(t('messages.saveSuccess'))
    }
    
    dialogVisible.value = false
    loadData()
  } catch (error) {
    console.error('Failed to save user:', error)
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
    name: '',
    display_name: '',
    email: '',
    password: '',
    new_password: '',
    is_admin: false
  })
  editingId.value = null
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

// Lifecycle
onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
.user-management {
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
    .pagination {
      margin-top: 20px;
      display: flex;
      justify-content: center;
    }
  }
}
</style>
