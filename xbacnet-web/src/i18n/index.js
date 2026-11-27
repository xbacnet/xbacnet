/**
 * XBACnet Web Management Interface
 * Internationalization Configuration
 */

import { createI18n } from 'vue-i18n'

// Import language files
import en from './locales/en.json'
import zhCN from './locales/zh-CN.json'
import zhTW from './locales/zh-TW.json'
import de from './locales/de.json'
import fr from './locales/fr.json'
import es from './locales/es.json'
import pt from './locales/pt.json'
import ru from './locales/ru.json'
import tr from './locales/tr.json'
import th from './locales/th.json'
import id from './locales/id.json'
import hi from './locales/hi.json'
import ar from './locales/ar.json'
import ms from './locales/ms.json'

// Get saved language from localStorage or default to Simplified Chinese
const savedLanguage = localStorage.getItem('language') || 'zh-CN'

// Create i18n instance
const i18n = createI18n({
  legacy: false, // Use Composition API mode
  locale: savedLanguage,
  fallbackLocale: 'en',
  messages: {
    en,
    'zh-CN': zhCN,
    'zh-TW': zhTW,
    de,
    fr,
    es,
    pt,
    ru,
    tr,
    th,
    id,
    hi,
    ar,
    ms
  }
})

export default i18n

// Available languages configuration
// 语言列表使用各自国家的原生文字，不进行翻译
export const availableLanguages = [
  { code: 'zh-CN', nativeName: '简体中文', flag: '🇨🇳' },
  { code: 'zh-TW', nativeName: '繁體中文', flag: '🇹🇼' },
  { code: 'en', nativeName: 'English', flag: '🇺🇸' },
  { code: 'de', nativeName: 'Deutsch', flag: '🇩🇪' },
  { code: 'fr', nativeName: 'Français', flag: '🇫🇷' },
  { code: 'es', nativeName: 'Español', flag: '🇪🇸' },
  { code: 'pt', nativeName: 'Português', flag: '🇵🇹' },
  { code: 'ru', nativeName: 'Русский', flag: '🇷🇺' },
  { code: 'tr', nativeName: 'Türkçe', flag: '🇹🇷' },
  { code: 'th', nativeName: 'ไทย', flag: '🇹🇭' },
  { code: 'id', nativeName: 'Bahasa Indonesia', flag: '🇮🇩' },
  { code: 'hi', nativeName: 'हिन्दी', flag: '🇮🇳' },
  { code: 'ar', nativeName: 'العربية', flag: '🇸🇦' },
  { code: 'ms', nativeName: 'Bahasa Melayu', flag: '🇲🇾' }
]