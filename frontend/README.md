# Vue 3 + Vite

This template should help get you started developing with Vue 3 in Vite. The template uses Vue 3 `<script setup>` SFCs, check out the [script setup docs](https://v3.vuejs.org/api/sfc-script-setup.html#sfc-script-setup) to learn more.

Learn more about IDE Support for Vue in the [Vue Docs Scaling up Guide](https://vuejs.org/guide/scaling-up/tooling.html#ide-support).

## 3D 侧栏 / 轮盘图标

唯一来源是 App：`D:\jizhi-app\assets\icons\sidebar`。
新增模块或换图后，在本目录执行：

```bash
npm run sync:icons
```

脚本会把 App 的 PNG 同步到 `public/assets/icons/sidebar`；
源目录可用 `JZ_APP_ICONS` 覆盖。`npm run build` 会先自动跑一次
（`prebuild`），源目录不存在的机器会跳过并继续构建。
网页轮盘、侧栏、登录页都从这里取图。
