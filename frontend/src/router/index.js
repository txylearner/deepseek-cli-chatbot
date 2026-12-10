/** 路由表：URL 到组件的映射；视图全部懒加载，首屏只下载当前页。 */

import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: '/chat' },
    {
      path: '/chat/:sessionId?',
      name: 'chat',
      component: () => import('@/views/ChatView.vue'),
      meta: { title: '聊天' },
    },
    {
      // 作业允许 /sessions 或 /about：/sessions 同时是后端接口路径，
      // 生产环境由同一个 8000 端口托管前端，直接访问会被 API 抢走，所以用 /about。
      path: '/about',
      name: 'about',
      component: () => import('@/views/SessionsView.vue'),
      meta: { title: '会话' },
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('@/views/NotFoundView.vue'),
    },
  ],
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · DeepSeek Agent` : 'DeepSeek Agent 对话'
})

export default router
