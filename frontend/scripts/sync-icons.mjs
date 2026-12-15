// 把 App 的 3D 侧栏图标同步到网页 public 目录。
//
// 图标唯一来源是 D:\jizhi-app\assets\icons\sidebar（App 端）。
// 网页轮盘 / 侧栏只读 public/assets/icons/sidebar；新增模块或换图后
// 先跑 `npm run sync:icons`，避免网页轮盘停在旧图或缺图。
//
// 可用 JZ_APP_ICONS 覆盖源目录（CI / 其他机器）。
import crypto from 'node:crypto'
import fs from 'node:fs'
import path from 'node:path'

const src = process.env.JZ_APP_ICONS || 'D:/jizhi-app/assets/icons/sidebar'
const dest = path.resolve('public/assets/icons/sidebar')

if (!fs.existsSync(src)) {
  console.warn(`[sync-icons] 源目录不存在，跳过：${src}`)
  process.exit(0)
}
fs.mkdirSync(dest, { recursive: true })

const names = fs
  .readdirSync(src)
  .filter(name => name.toLowerCase().endsWith('.png'))
  .sort()

let copied = 0
let skipped = 0
for (const name of names) {
  const from = path.join(src, name)
  const to = path.join(dest, name)
  const srcBuf = fs.readFileSync(from)
  if (fs.existsSync(to)) {
    const dstBuf = fs.readFileSync(to)
    if (srcBuf.equals(dstBuf)) {
      skipped += 1
      continue
    }
  }
  fs.writeFileSync(to, srcBuf)
  copied += 1
  console.log(`[sync-icons] ${name}`)
}

// URL 版本号：按最终图标内容算，图标不变 URL 不变；一变就破缓存。
const hash = crypto.createHash('sha1')
for (const name of names) {
  hash.update(name)
  hash.update(fs.readFileSync(path.join(dest, name)))
}
const version = hash.digest('hex').slice(0, 12)
fs.writeFileSync(
  path.resolve('src/utils/icon-version.js'),
  `// 由 scripts/sync-icons.mjs 生成，勿手改。\nexport const ICON_VERSION = '${version}'\n`,
)
console.log(`[sync-icons] 完成：更新 ${copied}，未变 ${skipped}，版本 ${version}（源：${src}）`)
