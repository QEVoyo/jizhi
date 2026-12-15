// 用本机 Chrome headless 把《项目白皮书》HTML 打印成 A4 PDF。
// 运行：node project1/docs/whitepaper/print_pdf.mjs
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const ROOT = path.resolve(HERE, '../../..')
const LIB = path.join(ROOT, '_competition/test-suite/webcheck/lib.mjs')
const HTML = path.join(HERE, '_whitepaper.html')
const OUT = path.join(ROOT, 'project1/docs/项目白皮书.pdf')

const { launch, newPage, sleep } = await import(pathToFileURL(LIB).href)

const b = await launch({ headless: true })
const p = await newPage(b)
try {
  await p.send('Emulation.setEmulatedMedia', { media: 'print' })
  await p.goto(pathToFileURL(HTML).href, { waitMs: 1800, timeout: 30000 })
  await sleep(1200)
  const r = await p.send('Page.printToPDF', {
    printBackground: true,
    paperWidth: 8.27,
    paperHeight: 11.69,
    marginTop: 0.65,
    marginBottom: 0.7,
    marginLeft: 0.65,
    marginRight: 0.65,
    displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate:
      '<div style="font-size:8px;width:100%;text-align:center;color:#8c8fa7;' +
      'font-family:Microsoft YaHei,sans-serif;">基智项目白皮书 · 第 ' +
      '<span class="pageNumber"></span> 页 / 共 ' +
      '<span class="totalPages"></span> 页</div>',
    preferCSSPageSize: false,
  })
  fs.writeFileSync(OUT, Buffer.from(r.result.data, 'base64'))
  console.log('saved', OUT, fs.statSync(OUT).size)
} finally {
  await p.close()
  await b.close()
}
process.exit(0)
