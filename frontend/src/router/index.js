import { createRouter, createWebHashHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    component: () => import('../layout/index.vue'),
    children: [
      {
        path: '/insurance-list',
        component: () => import('../views/InsuranceList.vue'),
        name: 'insurance-list'
      },
      {
        path: '/user-policies',
        component: () => import('../views/UserPolicies.vue'),
        name: 'user-policies'
      },

    ]
  },
  {
    path: '/admin',
    name: 'admin',
    component: () => import('../layout/admin_index.vue')
  },
  {
    path: '/home',
    name: 'home1',
    component: () => import('../layout/index.vue')
  },
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/Login.vue')
  },
  {
    path: '/payment',
    name: 'Payment',
    component: () => import('../views/Payment.vue')
  }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

export default router
