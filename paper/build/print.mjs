// Print an HTML file to an A4 PDF with Chrome, with a running footer.
// Usage: node print.mjs in.html out.pdf
import puppeteer from 'puppeteer-core'
const [, , input, output] = process.argv
const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox', '--allow-file-access-from-files'] })
const page = await browser.newPage()
await page.goto('file://' + input, { waitUntil: 'networkidle0' })
await page.evaluateHandle('document.fonts.ready')
const foot = `<div style="width:100%;font-family:'IBM Plex Mono',monospace;font-size:6.5pt;color:#7b8794;padding:0 19mm;display:flex;justify-content:space-between">
<span>Deconstructing QRIS · Zhans Wei Lab</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>`
await page.pdf({ path: output, format: 'A4', printBackground: true, displayHeaderFooter: true, headerTemplate: '<span></span>', footerTemplate: foot, preferCSSPageSize: true, tagged: true, outline: true })
await browser.close()
