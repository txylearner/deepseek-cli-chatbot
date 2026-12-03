# frontend —— 班级作业提交板

第七次作业：在第六次创建的 Vue 3 + Vite 工程里，用已讲过的 Vue 知识实现一个作业提交板。
**整页只写了一个 `src/App.vue`**——没有拆组件、没有接后端，也没有用 `watch` / 生命周期 / `localStorage`。

## 启动方式

~~~bash
cd frontend
npm install      # 首次运行；本目录已带 node_modules，可跳过
npm run dev      # http://localhost:5173
~~~

打包预览：

~~~bash
npm run build
npm run preview
~~~

## 本次实现的功能

| 区域 | 实现 |
| --- | --- |
| 页头 | 标题「班级作业提交板」、课程信息 `Web 前端开发 · 个人主页`、当天日期 `new Date().toLocaleDateString('zh-CN')` |
| 提示区 | `v-html` 渲染含 `<strong>` 的固定文案；外链用 `:href` + `target="_blank"` |
| 统计 | 总人数固定 40，已提交 / 未提交 / 完成率三个数字全部由列表 `computed` 派生 |
| 进度条 | 宽度用 `:style="{ width: rate + '%' }"`，状态用 `:class` 对象语法（`doing` / `done`） |
| 状态文案 | `v-if / v-else-if / v-else` 三态；「已有人提交」的提示用 `v-show` 控制 |
| 类型统计 | 个人主页 / 聊天机器人 / 其他三个数字，同样由列表经 `computed` 统计 |
| 表单 | 学号 / 姓名 / 项目地址 `v-model.trim` 必填，`<select v-model>` 选类型，备注 `maxlength="100"` + `{{ form.note.length }}/100` 字数 |
| 校验 | `<form @submit.prevent="submitForm">`；必填为空时在对应输入框下方用 `v-if` 显示错误，且不添加记录 |
| 列表 | `v-for` + `:key="record.id"`，显示学号、姓名、可点击的项目地址、类型徽标、备注（有才显示） |
| 删除 / 清空 | 单条「删除」用 `@click="removeRecord(record.id)"`；顶部「清空」`confirm` 后清空 |
| 空状态 | 列表为空时用 `v-else` 显示「暂无提交记录」 |
| 样式 | `<style scoped>`，卡片式布局、最大宽度 720px 居中、窄屏单列；输入框与按钮有 hover / focus 效果 |

## 用到的 Vue 知识点

`ref`、`computed`、`v-model`（含 `.trim`）、`v-if / v-else-if / v-else`、`v-show`、`v-for` / `:key`、
`:class` 对象语法、`:style` 动态样式、`@submit.prevent`、`v-html`、`:href` 绑定。

## 文件说明

| 文件 | 说明 |
| --- | --- |
| `src/App.vue` | 本次作业的全部实现（结构 + 逻辑 + 样式，单文件） |
| `src/assets/main.css` | 精简为 CSS 变量、重置与页面底色，组件样式都在 App.vue 里 |
| `index.html` | 标题改为「班级作业提交板」 |
| `src/main.js`、`vite.config.js`、`package.json` | 沿用第六次工程，未改动 |

> `src/components/`、`src/api/`、`src/theme.js` 等是第六次聊天界面的文件，本次既没有使用也没有修改（`main` 分支保持原样）。

## 数据说明

提交记录只保存在内存中，刷新页面即清空——本次作业不要求持久化，也没有使用 `localStorage`。
