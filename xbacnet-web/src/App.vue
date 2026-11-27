<template>
  <el-config-provider :locale="elementLocale">
    <div id="app">
      <!-- Login page - no sidebar -->
      <div v-if="!isAuthenticated" class="login-layout">
        <router-view />
      </div>

      <!-- Main layout - let router handle the layout -->
      <div v-else>
        <router-view />
      </div>
    </div>
  </el-config-provider>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useAuthStore } from '@/stores/auth'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import zhTw from 'element-plus/es/locale/lang/zh-tw'
import en from 'element-plus/es/locale/lang/en'

const authStore = useAuthStore()
const { locale } = useI18n()

const elementLocales = {
  en,
  'zh-CN': zhCn,
  'zh-TW': zhTw
}

const isAuthenticated = computed(() => authStore.isAuthenticated)
const elementLocale = computed(() => elementLocales[locale.value] || en)
</script>

<style lang="scss">
#app {
  height: 100vh;
  overflow: hidden;
}

// Global styles
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', '微软雅黑', Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

// Element Plus customization
.el-menu {
  border-right: none;
}

.el-menu-item {
  height: 50px;
  line-height: 50px;
}

.el-submenu__title {
  height: 50px;
  line-height: 50px;
}

// Custom scrollbar
::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

::-webkit-scrollbar-track {
  background: #1b1e22;
}

::-webkit-scrollbar-thumb {
  background: #4a515a;
}

::-webkit-scrollbar-thumb:hover {
  background: #6e767e;
}

// Login layout styles
.login-layout {
  height: 100vh;
  width: 100vw;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #1b1e22;
  background-image: linear-gradient(90deg, #c8922a 0 6px, transparent 6px);
}
</style>
