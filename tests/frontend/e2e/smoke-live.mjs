// Smoke test với backend THẬT (không giả lập API). Chỉ đọc: đăng nhập, mở vài trang, đăng xuất.
// Không đăng ký tài khoản, không gửi tin nhắn, không ghi dữ liệu.
// Phải bật rõ ràng và dùng tài khoản test có sẵn:
//   $env:E2E_LIVE='1'; $env:E2E_EMAIL='...'; $env:E2E_PASSWORD='...'; npm run test:e2e:live
// Frontend + backend phải đang chạy (start-web.cmd). Mặc định http://127.0.0.1:5173.
import { assert, expectPath, loginUi, origin, suite } from './_lib.mjs'

assert.equal(process.env.E2E_LIVE, '1', 'Đặt E2E_LIVE=1 để xác nhận chạy với backend thật')
const email = process.env.E2E_EMAIL
const password = process.env.E2E_PASSWORD
assert.ok(email && password, 'Thiếu E2E_EMAIL / E2E_PASSWORD (tài khoản test có sẵn)')

process.exitCode = await suite('smoke-live', (check) => {
  check('E2E-LV-01', 'Backend sống: /api/v1/lessons trả danh sách', async ({ page }) => {
    const response = await page.request.get(origin + '/api/v1/lessons?grade_level=3')
    assert.equal(response.status(), 200)
    assert.ok(Array.isArray(await response.json()))
  })

  check('E2E-LV-02', 'Đăng nhập thật → mở lớp, tiến độ, gia sư → đăng xuất', async ({ page }) => {
    await loginUi(page, email, password)
    await page.waitForURL((url) => url.pathname !== '/login')
    for (const path of ['/lessons/3', '/progress', '/ai-tutor', '/profile']) {
      await page.goto(origin + path)
      await page.waitForLoadState('networkidle')
      await expectPath(page, path)
    }
    await page.getByRole('button', { name: /^Tài khoản/ }).click()
    await page.getByRole('button', { name: 'Đăng xuất' }).click()
    await expectPath(page, '/login')
  })
})
