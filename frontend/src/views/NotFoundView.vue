<template>
  <div class="not-found">
    <p class="code">404</p>
    <h1>页面不存在</h1>
    <p class="desc">地址可能拼错了，或者这个页面还没实现。</p>
    <router-link to="/chat" class="back">回到聊天</router-link>
  </div>
</template>

<style scoped>
.not-found {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  flex: 1;
  min-height: 0;
  text-align: center;
  padding: 24px;
}

.code {
  font-size: 64px;
  font-weight: 700;
  line-height: 1;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

h1 {
  font-size: 17px;
  font-weight: 650;
}

.desc {
  font-size: 12.5px;
  color: var(--text-3);
}

.back {
  margin-top: 8px;
  padding: 8px 18px;
  border-radius: 10px;
  font-size: 12.5px;
  font-weight: 600;
  color: #fff;
  text-decoration: none;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  box-shadow: 0 10px 24px var(--accent-glow);
}
</style>
