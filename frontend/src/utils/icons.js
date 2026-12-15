// 3D 侧栏 / 轮盘图标 URL。
//
// ⚠️ 图标在 /assets 下，Vercel 给的是 max-age=1 年 + immutable；
// 只换文件、不改文件名时浏览器会一直用旧图。这里带一个由
// scripts/sync-icons.mjs 按图标内容算出的版本号，图标一变 URL 就变。
import { ICON_VERSION } from './icon-version'

export const iconBase = '/assets/icons/sidebar/'

export function iconPath(name) {
  return `${iconBase}${name}?v=${ICON_VERSION}`
}
