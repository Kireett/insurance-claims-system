import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import store from './store'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'

// 屏蔽 ResizeObserver 相关警告
if (process.env.NODE_ENV === 'development') {
    const originalError = console.error;
    console.error = (...args) => {
        if (args.some(arg => typeof arg === 'string' && arg.includes('ResizeObserver'))) return;
        originalError.apply(console, args);
    };
}

const app = createApp(App);
app.use(store).use(router).use(ElementPlus).mount('#app');