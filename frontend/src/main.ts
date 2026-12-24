import { createApp } from 'vue'

import App from './App.vue'
import { initTheme } from './composables/useTheme'
import { vTooltip } from './directives/tooltip'
import { loadPluginFrontendModules } from './plugins/runtime'
import router from './router'
import './styles.css'

initTheme()
void loadPluginFrontendModules()
createApp(App).directive('tooltip', vTooltip).use(router).mount('#app')
