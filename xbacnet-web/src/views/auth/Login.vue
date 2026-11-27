<template>
  <div class="login-container">
    <div class="login-box">
      <!-- Logo and Title -->
      <div class="login-header">
        <div class="logo">
          <el-icon :size="28" color="#c8922a"><Setting /></el-icon>
        </div>
        <h1>xBACnet</h1>
        <p>{{ $t('app.description') }}</p>
      </div>

      <!-- Login Form -->
      <el-form
        ref="loginFormRef"
        :model="loginForm"
        :rules="loginRules"
        class="login-form"
        @submit.prevent="handleLogin"
      >
        <el-form-item>
          <el-select
            v-model="selectedLanguage"
            class="language-select"
            size="large"
          >
            <el-option
              v-for="lang in availableLanguages"
              :key="lang.code"
              :label="lang.nativeName"
              :value="lang.code"
            />
          </el-select>
        </el-form-item>

        <el-form-item prop="name">
          <el-input
            v-model="loginForm.name"
            :placeholder="$t('auth.username')"
            size="large"
            :prefix-icon="User"
            clearable
          />
        </el-form-item>

        <el-form-item prop="password">
          <el-input
            v-model="loginForm.password"
            type="password"
            :placeholder="$t('auth.password')"
            size="large"
            :prefix-icon="Lock"
            show-password
            clearable
            @keyup.enter="handleLogin"
          />
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            @click="handleLogin"
            class="login-button"
          >
            {{ loading ? $t('common.loading') : $t('auth.login') }}
          </el-button>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useLanguageStore } from '@/stores/language'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { useI18n } from 'vue-i18n'

const router = useRouter()
const authStore = useAuthStore()
const languageStore = useLanguageStore()
const { t: $t, locale } = useI18n()
const availableLanguages = languageStore.getAvailableLanguages()

const selectedLanguage = computed({
  get: () => languageStore.currentLanguage,
  set: (langCode) => {
    languageStore.setLanguage(langCode)
    locale.value = langCode
  }
})

// Form data
const loginForm = reactive({
  name: '',
  password: ''
})

const loginFormRef = ref()
const loading = ref(false)

// Form validation rules
const loginRules = {
  name: [
    { required: true, message: 'Please enter username', trigger: 'blur' }
  ],
  password: [
    { required: true, message: 'Please enter password', trigger: 'blur' }
  ]
}

// Methods
async function handleLogin() {
  if (!loginFormRef.value) return

  try {
    const valid = await loginFormRef.value.validate()
    if (!valid) return

    loading.value = true

    const result = await authStore.login(loginForm)

    if (result.success) {
      ElMessage.success($t('auth.loginSuccess'))
      router.push('/dashboard')
    } else {
      ElMessage.error(result.error || $t('auth.loginFailed'))
    }
  } catch (error) {
    console.error('Login error:', error)
    ElMessage.error($t('auth.loginFailed'))
  } finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  background: transparent;
  padding: 20px;
  --el-color-primary: #c8922a;
}

.login-box {
  width: 100%;
  max-width: 400px;
  background: #262a2f;
  border: 1px solid #3e444c;
  border-radius: 2px;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.35);
  padding: 36px 32px 28px;
}

.login-header {
  text-align: center;
  margin-bottom: 28px;
  padding-bottom: 18px;
  border-bottom: 1px solid #3e444c;

  .logo {
    margin-bottom: 14px;
  }

  h1 {
    font-size: 26px;
    font-weight: 600;
    letter-spacing: 0.06em;
    color: #e6e8eb;
    margin-bottom: 8px;
  }

  p {
    color: #9aa1a9;
    font-size: 13px;
    line-height: 1.5;
  }
}

.login-form {
  .el-form-item {
    margin-bottom: 18px;
  }

  :deep(.el-input__wrapper) {
    background-color: #1b1e22;
    border-radius: 2px;
    box-shadow: 0 0 0 1px #4a515a inset;
  }

  :deep(.el-input__wrapper:hover) {
    box-shadow: 0 0 0 1px #6a727c inset;
  }

  :deep(.el-input__wrapper.is-focus) {
    box-shadow: 0 0 0 1px #c8922a inset;
  }

  :deep(.el-input__inner) {
    color: #e6e8eb;
  }

  :deep(.el-input__prefix),
  :deep(.el-input__suffix),
  :deep(.el-select__caret) {
    color: #8b939c;
  }

  .language-select {
    width: 100%;
  }

  :deep(.el-select__wrapper) {
    background-color: #1b1e22;
    border-radius: 2px;
    box-shadow: 0 0 0 1px #4a515a inset;
  }

  :deep(.el-select__wrapper.is-focused) {
    box-shadow: 0 0 0 1px #c8922a inset;
  }

  :deep(.el-select__placeholder),
  :deep(.el-select__selected-item) {
    color: #e6e8eb;
  }

  .login-button {
    width: 100%;
    height: 42px;
    border-radius: 2px;
    font-size: 15px;
    font-weight: 600;
    letter-spacing: 0.08em;
    color: #1b1e22;
    background-color: #c8922a;
    border-color: #a87820;
  }

  .login-button:hover,
  .login-button:focus {
    color: #1b1e22;
    background-color: #d7a33a;
    border-color: #c8922a;
  }
}

// Responsive design
@media (max-width: 480px) {
  .login-box {
    padding: 30px 20px;
  }

  .login-header h1 {
    font-size: 24px;
  }
}
</style>
