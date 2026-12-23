import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import './style.css'
import Cart from './views/Cart.vue'
import Contact from './views/Contact.vue'
import Home from './views/Home.vue'
import Products from './views/Products.vue'
import Shop from './views/Shop.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: Home },
    { path: '/products', component: Products },
    { path: '/cart', component: Cart },
    { path: '/contact', component: Contact },
    { path: '/shop', component: Shop },
    { path: '/:rest(.*)*', redirect: '/' },
  ],
  scrollBehavior: () => ({ top: 0 }),
})

createApp(App).use(router).mount('#app')
