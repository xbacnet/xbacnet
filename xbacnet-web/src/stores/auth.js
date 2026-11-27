/**
 * Authentication Store
 * Manages user authentication state
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { apiService } from '@/services/api'

export const useAuthStore = defineStore('auth', () => {
  // State
  const user = ref(null)
  const token = ref(localStorage.getItem('token'))
  const isAuthenticated = ref(false)

  // Getters
  const currentUser = computed(() => user.value)
  const isLoggedIn = computed(() => isAuthenticated.value && user.value)
  const isAdmin = computed(() => user.value?.is_admin || false)

  // Actions
  async function login(credentials) {
    try {
      const response = await apiService.login(credentials)

      if (response.success) {
        user.value = response.user
        isAuthenticated.value = true
        localStorage.setItem('user', JSON.stringify(response.user))

        if (response.token) {
          token.value = response.token
          localStorage.setItem('token', response.token)
        }

        return { success: true, user: response.user }
      } else {
        return { success: false, error: response.error }
      }
    } catch (error) {
      console.error('Login error:', error)
      return {
        success: false,
        error: error.response?.data?.error || 'Login failed'
      }
    }
  }

  async function logout() {
    try {
      const payload = {}
      if (token.value) {
        payload.token = token.value
      } else if (user.value?.uuid) {
        payload.uuid = user.value.uuid
      } else if (user.value?.id) {
        payload.user_id = user.value.id
      }
      if (Object.keys(payload).length) {
        await apiService.logout(payload)
      }
    } catch (error) {
      console.error('Logout error:', error)
    } finally {
      // Clear authentication state
      user.value = null
      token.value = null
      isAuthenticated.value = false
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    }
  }

  function setUser(userData) {
    user.value = userData
    isAuthenticated.value = true
  }

  function clearAuth() {
    user.value = null
    token.value = null
    isAuthenticated.value = false
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  // Initialize authentication state
  function initAuth() {
    const storedToken = localStorage.getItem('token')
    const storedUser = localStorage.getItem('user')

    if (storedToken) {
      token.value = storedToken
      if (storedUser) {
        try {
          user.value = JSON.parse(storedUser)
        } catch (error) {
          console.error('Error parsing stored user data:', error)
          localStorage.removeItem('user')
          user.value = null
        }
      }
      isAuthenticated.value = true
    } else {
      localStorage.removeItem('user')
      token.value = null
      user.value = null
      isAuthenticated.value = false
    }
  }

  return {
    // State
    user,
    token,
    isAuthenticated,

    // Getters
    currentUser,
    isLoggedIn,
    isAdmin,

    // Actions
    login,
    logout,
    setUser,
    clearAuth,
    initAuth
  }
})
