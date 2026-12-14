// E2E thật: trình duyệt → Vite → FastAPI → PGlite. KHÔNG giả lập API.
// Chạy qua tests/backend/e2e/test_fullstack.py (tự bật DB, backend, frontend trên cổng tạm).
// Các bước nối tiếp nhau trên cùng một học sinh, như một buổi dùng thật.
import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { mkdirSync } from 'node:fs'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

const require = createRequire(new URL('../package.json', import.meta.url))
const { chromium } = require('playwright')

const web = process.env.E2E_FRONTEND_URL
const api = process.env.E2E_API_URL
const password = process.env.E2E_PASSWORD
const workbookLesson = process.env.E2E_WORKBOOK_LESSON_ID
const practiceLesson = process.env.E2E_PRACTICE_LESSON_ID
const admin = { email: process.env.E2E_ADMIN_EMAIL, password: process.env.E2E_ADMIN_PASSWORD }
for (const [name, value] of Object.entries({ web, api, password, workbookLesson, practiceLesson, adminEmail: admin.email })) {
  assert.ok(value, `Thiếu biến ${name}; hãy chạy qua pytest tests/backend/e2e`)
}
for (const url of [web, api]) assert.equal(new URL(url).hostname, '127.0.0.1', 'Chỉ chạy trên máy local')

const shots = fileURLToPath(new URL('../../../tmp/e2e-backend/', import.meta.url))
mkdirSync(shots, { recursive: true })

const student = { name: 'Bé Na E2E', email: `e2e-${randomUUID().slice(0, 8)}@example.com`, password }
const newName = 'Bé Na Đã Đổi Tên'
const newPassword = 'MatKhauMoi123!'
const chatQuestion = `Chuột máy tính dùng để làm gì? (${randomUUID().slice(0, 6)})`

async function launch() {
  let lastError
  for (const channel of [process.env.E2E_BROWSER_CHANNEL, 'chrome', 'msedge'].filter(Boolean)) {
    try { return await chromium.launch({ headless: process.env.E2E_HEADED !== '1', channel }) } catch (error) { lastError = error }
  }
  throw lastError
}

const go = (page, path) => page.goto(web + path, { waitUntil: 'domcontentloaded' })

async function loginUi(page, email, pass) {
  await go(page, '/login')
  await page.getByLabel('Email').fill(email)
  await page.getByPlaceholder('Nhập mật khẩu').fill(pass)
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
}

async function logoutUi(page) {
  await page.getByRole('button', { name: /^Tài khoản/ }).click()
  await page.getByRole('button', { name: 'Đăng xuất' }).click()
  await page.waitForURL((url) => !['/profile', '/ai-tutor'].includes(url.pathname))
}

async function apiLogin(email, pass) {
  const response = await fetch(`${api}/api/v1/auth/login`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password: pass }) })
  return response.status
}

const browser = await launch()
const context = await browser.newContext({ viewport: { width: 1280, height: 900 } })
const page = await context.newPage()
page.setDefaultTimeout(15000)
const pageErrors = []
page.on('pageerror', (error) => pageErrors.push(error.message))
const apiErrors = []
page.on('response', async (response) => {
  if (process.env.E2E_DEBUG && /\/api\/v1\/(week6|learning-sessions)/.test(response.url())) {
    const request = response.request()
    console.log(`DEBUG ${request.method()} ${new URL(response.url()).pathname} ${response.status()} ${(request.postData() ?? '').slice(0, 120)} => ${(await response.text().catch(() => '')).slice(0, 160)}`)
  }
  if (response.url().includes('/api/v1/') && response.status() >= 500) apiErrors.push(`${response.status()} ${response.url()}`)
})

let failed = 0
async function check(id, title, fn) {
  pageErrors.length = 0
  try {
    await fn()
    assert.deepEqual(pageErrors, [], 'Có lỗi JavaScript trên trang')
    console.log(`PASS ${id} ${title}`)
  } catch (error) {
    failed += 1
    const shot = `${shots}${id}.png`
    await page.screenshot({ path: shot, fullPage: true }).catch(() => {})
    console.log(`FAIL ${id} ${title}\n     ${String(error.message).split('\n')[0]}\n     ảnh: ${shot}`)
  }
}

await check('E2E-BE-01', 'Đăng ký qua giao diện → backend lưu tài khoản; đăng ký trùng email bị từ chối', async () => {
  const register = async () => {
    await go(page, '/register')
    await page.getByPlaceholder('Nhập họ và tên').fill(student.name)
    await page.getByPlaceholder('name@example.com').fill(student.email)
    await page.getByPlaceholder('Ít nhất 8 ký tự').fill(student.password)
    await page.getByPlaceholder('Nhập lại mật khẩu').fill(student.password)
    await page.getByRole('button', { name: 'Đăng ký', exact: true }).click()
  }
  await register()
  await page.getByText('Đăng ký thành công').waitFor()
  assert.equal(await page.getByLabel('Email').inputValue(), student.email)
  await register()
  // Backend cố ý không nói email đã tồn tại (chống dò tài khoản).
  await page.getByRole('alert').filter({ hasText: 'Không thể đăng ký bằng email này.' }).waitFor()
})

await check('E2E-BE-02', 'Sai mật khẩu → backend trả 401, giao diện báo lỗi, vẫn ở trang đăng nhập', async () => {
  await loginUi(page, student.email, 'SaiMatKhau123')
  await page.getByRole('alert').filter({ hasText: 'Thông tin đăng nhập không hợp lệ' }).waitFor()
  assert.equal(new URL(page.url()).pathname, '/login')
})

await check('E2E-BE-03', 'Đăng nhập lần đầu → chọn lớp 3 → lớp được lưu, tải lại không hỏi lại', async () => {
  await loginUi(page, student.email, student.password)
  const dialog = page.getByRole('dialog', { name: /em học lớp mấy/ })
  await dialog.waitFor()
  await dialog.getByRole('button', { name: /Lớp 3/ }).click()
  await dialog.waitFor({ state: 'detached' })
  await page.reload({ waitUntil: 'domcontentloaded' })
  await page.getByRole('button', { name: /^Tài khoản/ }).waitFor()
  assert.equal(await page.getByRole('dialog', { name: /em học lớp mấy/ }).count(), 0)
})

await check('E2E-BE-04', 'Danh sách chủ đề/bài học lớp 3 lấy từ DB thật', async () => {
  await go(page, '/lessons/3')
  // Tên chủ đề lấy từ DB thật (seed), không phải dữ liệu giả của frontend.
  await page.getByRole('heading', { name: 'Khám phá máy tính' }).waitFor()
  // Thẻ gần nhất chứa tiêu đề chủ đề (có thể có chủ đề khác do admin tạo đứng trước).
  await page.getByRole('heading', { name: 'Khám phá máy tính' })
    .locator('xpath=ancestor::*[.//a[contains(., "Xem các bài học trong chủ đề")]][1]')
    .getByRole('link', { name: 'Xem các bài học trong chủ đề' }).click()
  await page.getByRole('link', { name: /Bài 1\. Các thành phần của máy tính/ }).waitFor()
})

await check('E2E-BE-05', 'Đổi tên ở Hồ sơ → lưu vào backend, tải lại vẫn giữ tên mới', async () => {
  await go(page, '/profile')
  await page.getByRole('button', { name: 'Sửa tên' }).click()
  await page.getByLabel('Tên của em').fill(newName)
  await page.getByRole('button', { name: 'Lưu', exact: true }).click()
  await page.getByText(newName).first().waitFor()
  await page.reload({ waitUntil: 'domcontentloaded' })
  await page.getByText(newName).first().waitFor()
})

await check('E2E-BE-06', 'Hỏi Tí Bot → câu hỏi và câu trả lời hiện ra; tải lại thấy trong lịch sử', async () => {
  await go(page, '/ai-tutor')
  await page.getByLabel('Câu hỏi gửi Tí Bot').fill(chatQuestion)
  await page.getByRole('button', { name: 'Gửi', exact: true }).click()
  const log = page.getByLabel('Cuộc trò chuyện với Tí Bot')
  await log.getByText(chatQuestion).waitFor()
  // Provider "fake": backend trả câu dự phòng, không gọi LLM thật.
  // Chờ đúng bong bóng trả lời của backend (provider "fake" trả câu dự phòng) rồi mới tải lại,
  // để chắc request "chat" đã xong.
  // Câu dự phòng nói rõ lý do (vd. "Gia sư AI chưa tìm thấy nội dung sách…"); câu chung cũ vẫn được chấp nhận.
  await log.getByText(/Gia sư AI chưa|Chưa thể tạo phản hồi lúc này/).first().waitFor()
  await page.waitForResponse((r) => r.url().endsWith('/api/v1/week6/sessions') && r.request().method() === 'GET')
    .catch(() => {})
  await page.reload({ waitUntil: 'domcontentloaded' })
  // Tải lại: mở lại đúng cuộc trò chuyện, lịch sử đặt tên theo câu hỏi đầu tiên.
  await log.getByText(chatQuestion).waitFor()
  const history = page.getByRole('complementary', { name: 'Các cuộc trò chuyện' })
  await history.getByText(chatQuestion.slice(0, 20)).first().waitFor()
})

await check('E2E-BE-07', 'Vở bài tập F1-B1: làm 3 câu tự luận → nộp → backend lưu; tải lại không nộp lại được', async () => {
  await go(page, `/learn/${workbookLesson}/workbook`)
  const nav = page.getByRole('navigation', { name: 'Chọn câu hỏi' })
  for (const n of [1, 2, 3]) {
    await nav.getByRole('button', { name: String(n), exact: true }).click()
    await page.getByLabel('Bài làm của em').fill(`Em làm câu ${n} theo từng bước.`)
  }
  await page.getByRole('button', { name: 'Nộp bài' }).click()
  await page.getByText(/Bài đã nộp/).first().waitFor()
  await page.reload({ waitUntil: 'domcontentloaded' })
  await page.getByText(/Bài đã nộp/).first().waitFor()
  assert.ok(await page.getByLabel('Bài làm của em').isDisabled(), 'Đã nộp thì không sửa được')
})

await check('E2E-BE-11', 'Luyện tập với Tí Bot: 8 câu đã duyệt, sai → gợi ý → đúng, trang kết quả đúng số liệu', async () => {
  await go(page, `/learn/${practiceLesson}/practice`)
  await page.getByRole('button', { name: 'Bắt đầu luyện tập' }).click()
  const hints = page.getByRole('region', { name: 'Gợi ý' })
  for (let n = 1; n <= 8; n += 1) {
    await page.getByText(`Câu ${n}`, { exact: true }).waitFor()
    if (n === 1) {
      // Chưa mở gợi ý nào; sai lần 1 mới mở gợi ý mức 1 (mức 2 vẫn khóa).
      await hints.getByText('🔒 Mở khi em trả lời sai lần 1').waitFor()
      await page.getByRole('radio', { name: /Chuột/ }).and(page.locator(':enabled')).click()
      await page.getByText('Chưa đúng rồi, em thử suy nghĩ thêm nhé.').waitFor()
      await hints.getByText('Nhìn vào các phím.').waitFor()
      assert.equal(await hints.getByText('Thiết bị có chữ cái.').count(), 0)
    }
    await page.getByRole('radio', { name: /Bàn phím/ }).and(page.locator(':enabled')).click()
    if (n === 8) break  // câu cuối: giao diện chuyển thẳng sang trang kết quả
    await page.getByText('Chính xác! Em giỏi lắm!').waitFor()
    await page.getByRole('button', { name: /Câu tiếp theo/ }).click()
  }
  await page.waitForURL((url) => url.pathname === `/learn/${practiceLesson}/practice/result`)
  const stat = (label) => page.locator('article').filter({ hasText: label }).locator('p').first()
  assert.match(await stat('Đã hoàn thành').textContent(), /^8/)
  assert.match(await stat('Đúng ngay lần đầu').textContent(), /^7/)
  assert.match(await stat('Đúng sau khi thử lại').textContent(), /^1/)
  assert.match(await stat('Số lần trả lời').textContent(), /^9/)
})

await check('E2E-BE-08', 'Đổi mật khẩu → backend thu hồi mật khẩu cũ, đăng nhập bằng mật khẩu mới', async () => {
  await go(page, '/profile')
  await page.getByRole('button', { name: /Đổi mật khẩu/ }).click()
  await page.getByLabel('Mật khẩu hiện tại').fill(student.password)
  await page.getByLabel('Mật khẩu mới (ít nhất 8 ký tự)').fill(newPassword)
  await page.getByLabel('Nhập lại mật khẩu mới').fill(newPassword)
  await page.getByRole('button', { name: 'Lưu mật khẩu' }).click()
  await page.getByText('Đã đổi mật khẩu').waitFor()
  assert.equal(await apiLogin(student.email, student.password), 401)
  assert.equal(await apiLogin(student.email, newPassword), 200)
  await context.clearCookies()
  await page.evaluate(() => { localStorage.clear(); sessionStorage.clear() })
  await loginUi(page, student.email, newPassword)
  await page.waitForURL((url) => url.pathname !== '/login')
  await logoutUi(page)
})

await check('E2E-BE-09', 'Admin đăng nhập → Quản lý học sinh thấy học sinh mới → khóa tài khoản', async () => {
  await loginUi(page, admin.email, admin.password)
  await page.waitForURL((url) => url.pathname.startsWith('/admin'))
  await go(page, '/admin/students')
  await page.getByRole('heading', { name: 'Quản lý học sinh' }).waitFor()
  const card = page.locator('article').filter({ hasText: newName })
  await card.getByText(student.email.slice(0, 12)).waitFor()
  await card.getByRole('button', { name: 'Xem chi tiết' }).click()
  const dialog = page.getByRole('dialog', { name: newName })
  page.once('dialog', (confirm) => confirm.accept())
  await dialog.getByRole('button', { name: '🔒 Khóa tài khoản' }).click()
  await dialog.getByRole('status').filter({ hasText: 'Đã khóa tài khoản.' }).waitFor()
  await dialog.getByRole('button', { name: '🔓 Mở khóa tài khoản' }).waitFor()
})

await check('E2E-BE-10', 'Tài khoản bị khóa không đăng nhập được; khách mở trang riêng bị đưa về /about', async () => {
  await page.evaluate(() => { localStorage.clear(); sessionStorage.clear() })
  await loginUi(page, student.email, newPassword)
  await page.getByRole('alert').waitFor()
  assert.equal(new URL(page.url()).pathname, '/login')
  await go(page, '/progress')
  await page.waitForURL((url) => url.pathname === '/about')
})

await browser.close()
if (apiErrors.length) console.log(`API 5xx trong lúc chạy: ${apiErrors.join(', ')}`)
console.log('SUMMARY ' + JSON.stringify({
  student_email: student.email, student_name: newName, chat_question: chatQuestion, locked_email: student.email,
}))
process.exitCode = failed ? 1 : 0
