// Grade scope checks against the local app and its real Week 4 demo backend.
import assert from 'node:assert/strict'
import { randomBytes, randomUUID } from 'node:crypto'
import { mkdirSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

const require = createRequire(new URL('../../backend/tests/package.json', import.meta.url))
const { chromium } = require('playwright')
const origin = new URL(process.env.WEEK4_FRONTEND_URL || 'http://127.0.0.1:5173').origin
assert.equal(new URL(origin).hostname, '127.0.0.1', 'Local test only')
const output = fileURLToPath(new URL('../../docs/acceptance/week4/', import.meta.url))
mkdirSync(output, { recursive: true })
const browser = await chromium.launch({ headless: true, channel: process.env.WEEK4_BROWSER_CHANNEL || 'chrome' })
const checks = []
const record = (check) => { checks.push(check); console.log('PASS ' + check) }

try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 960 } })
  page.setDefaultTimeout(15000)
  const errors = []
  page.on('pageerror', (error) => errors.push(error.message))
  const button = (name) => page.getByRole('button', { name, exact: true })
  const field = (name) => page.getByLabel(name, { exact: true })
  const gradeSelect = () => page.getByRole('combobox').first()
  const options = async (select) => {
    await select.waitFor({ state: 'visible' })
    return select.locator('option:not([value=""]):not([value="all"])').allTextContents()
  }
  const assertNoRemovedGrades = async () => assert.doesNotMatch(await page.locator('body').innerText(), /[Ll]ớp\s+[12](?!\d)/u)
  const responseFor = (path, method) => page.waitForResponse((response) =>
    new URL(response.url()).pathname === '/api/v1' + path && response.request().method() === method)
  const idleChat = () => page.waitForFunction(() => document.querySelector('[aria-label="Lịch sử trò chuyện"]')?.getAttribute('aria-busy') === 'false')

  await page.goto(origin)
  await page.getByRole('heading', { name: 'Chọn lớp học', exact: true }).waitFor()
  assert.deepEqual(await page.getByRole('heading', { level: 3 }).allTextContents(), ['Lớp 3', 'Lớp 4', 'Lớp 5'])
  await assertNoRemovedGrades()
  await page.screenshot({ path: output + '/grades-home.png', fullPage: true })
  record('home_only_grades_3_4_5')

  const topics = {
    3: ['Thư mục và tệp', 'Khám phá Internet', 'Soạn thảo văn bản', 'An toàn trên môi trường số'],
    4: ['Tạo bài trình chiếu', 'Soạn thảo văn bản', 'Tìm kiếm thông tin'],
    5: ['Làm quen với lập trình', 'Tạo sản phẩm số', 'Văn hóa và an toàn số'],
  }
  for (const grade of [3, 4, 5]) {
    await page.goto(origin)
    await page.getByRole('button', { name: new RegExp(`Lớp ${grade}`) }).click()
    await page.waitForURL((url) => url.pathname === `/lessons/${grade}`)
    await page.getByRole('heading', { name: `Chủ đề Tin học lớp ${grade}`, exact: true }).waitFor()
    assert.deepEqual(await page.getByRole('heading', { level: 3 }).allTextContents(), topics[grade])
    await page.reload()
    await page.getByRole('heading', { name: `Chủ đề Tin học lớp ${grade}`, exact: true }).waitFor()
    assert.deepEqual(await page.getByRole('heading', { level: 3 }).allTextContents(), topics[grade])
  }
  record('grades_3_4_5_navigation_reload_and_unchanged_topics')

  for (const path of ['1', '2', '0', '6', '-1', 'abc', '3.5', '03', '%31', '1/topics/computer-parts', '2/topics/typing', '1?grade=3', '']) {
    await page.goto(origin + '/lessons/' + path)
    await page.waitForURL((url) => url.pathname === '/')
    await page.getByRole('heading', { name: 'Chọn lớp học', exact: true }).waitFor()
    await assertNoRemovedGrades()
  }
  record('invalid_and_obsolete_nested_grade_urls_redirect_home')

  await page.goto(origin + '/lessons/computer-parts')
  await page.getByRole('heading', { name: /Các bộ phận của máy tính/ }).waitFor()
  await page.goto(origin + '/lessons/computer-parts/exercise')
  await page.getByText('Tin học lớp 3', { exact: true }).last().waitFor()
  assert.equal(new URL(page.url()).pathname, '/lessons/computer-parts/exercise')
  record('existing_grade_3_lesson_and_exercise_routes_preserved')

  await page.goto(origin + '/students')
  assert.deepEqual(await options(field('Lọc theo lớp')), ['Lớp 3', 'Lớp 4', 'Lớp 5'])
  assert.equal(await page.locator('tbody tr').count(), 3)
  await assertNoRemovedGrades()
  for (const grade of [3, 4, 5]) {
    await field('Lọc theo lớp').selectOption(String(grade))
    assert.equal(await page.locator('tbody tr').count(), 1)
    assert.equal(await page.locator('tbody tr td').nth(1).innerText(), `Lớp ${grade}`)
  }
  record('student_filter_and_sample_data_only_supported_grades')
  await page.goto(origin + '/admin/lessons')
  await button('+ Tạo bài học mới').click()
  assert.deepEqual(await options(page.getByRole('combobox', { name: /Khối lớp/ })), ['Lớp 3', 'Lớp 4', 'Lớp 5'])
  for (const grade of [3, 4, 5]) {
    await page.getByRole('combobox', { name: /Khối lớp/ }).selectOption({ label: `Lớp ${grade}` })
    assert.equal(await page.getByRole('combobox', { name: /Khối lớp/ }).inputValue(), `Lớp ${grade}`)
  }
  await assertNoRemovedGrades()
  record('lesson_editor_only_supported_grades')
  await page.goto(origin + '/progress')
  await assertNoRemovedGrades()
  await page.getByRole('heading', { name: 'Tin học lớp 3', exact: true }).waitFor()
  assert.doesNotMatch(await page.locator('body').innerText(), /Làm quen chuột và bàn phím|Thông tin và dữ liệu/)
  record('out_of_scope_progress_samples_removed')

  await page.evaluate(() => {
    for (const storage of [localStorage, sessionStorage]) {
      storage.setItem('genai-grade:legacy-one', '1')
      storage.setItem('genai-grade:legacy-two', '2')
      storage.setItem('genai-grade:keep-three', '3')
      storage.setItem('unrelated-value', '2')
    }
  })
  await page.reload()
  assert.equal(await page.evaluate(() => [localStorage, sessionStorage].every((storage) =>
    storage.getItem('genai-grade:legacy-one') === null && storage.getItem('genai-grade:legacy-two') === null &&
    storage.getItem('genai-grade:keep-three') === '3' && storage.getItem('unrelated-value') === '2')), true)
  record('migrate_both_storage_types_without_touching_unrelated_values')

  const email = `grades-ui-${randomUUID()}@example.com`
  const password = randomBytes(24).toString('base64url')
  await page.goto(origin + '/register')
  assert.deepEqual(await options(gradeSelect()), ['Lớp 3', 'Lớp 4', 'Lớp 5'])
  assert.equal(await gradeSelect().inputValue(), '3')
  await field('Họ và tên').fill('Học sinh kiểm tra khối lớp')
  await field('Email').fill(email)
  await gradeSelect().selectOption('5')
  await field('Mật khẩu').fill(password)
  await field('Xác nhận mật khẩu').fill(password)
  const registered = responseFor('/auth/register', 'POST')
  await button('Đăng ký').click()
  const registration = await registered
  assert.equal(registration.status(), 201)
  assert.deepEqual(Object.keys(registration.request().postDataJSON()).sort(), ['email', 'name', 'password'])
  const { student } = await registration.json()
  await page.waitForURL((url) => url.pathname === '/login')
  await field('Mật khẩu').fill(password)
  await button('Đăng nhập').click()
  await page.waitForURL((url) => url.pathname === '/ai-tutor')
  await idleChat()
  record('register_grade_5_and_login_with_unchanged_api_payload')

  await page.goto(origin + '/profile')
  await page.getByRole('heading', { name: 'Hồ sơ cá nhân', exact: true }).waitFor()
  assert.equal(await gradeSelect().inputValue(), '5')
  assert.deepEqual(await options(gradeSelect()), ['Lớp 3', 'Lớp 4', 'Lớp 5'])
  for (const grade of [3, 4, 5]) {
    await button('✏️ Chỉnh sửa hồ sơ').click()
    await gradeSelect().selectOption(String(grade))
    await button('Lưu thay đổi').click()
    await page.reload()
    await page.getByRole('heading', { name: 'Hồ sơ cá nhân', exact: true }).waitFor()
    assert.equal(await gradeSelect().inputValue(), String(grade))
  }
  record('profile_saves_and_restores_each_supported_grade')

  await page.evaluate((id) => {
    localStorage.setItem(`genai-grade:${id}`, '1')
    sessionStorage.setItem(`genai-grade:${id}`, '2')
  }, student.id)
  await page.reload()
  await page.getByText('Vui lòng chọn lại lớp 3, lớp 4 hoặc lớp 5.', { exact: true }).waitFor()
  assert.equal(await gradeSelect().inputValue(), '')
  assert.equal(await gradeSelect().isEnabled(), true)
  assert.equal(await button('Lưu thay đổi').isDisabled(), true)
  assert.equal(await page.evaluate((id) => localStorage.getItem(`genai-grade:${id}`) === null &&
    sessionStorage.getItem(`genai-grade:${id}`) === null && Boolean(sessionStorage.getItem('genai-access-token')), student.id), true)
  await assertNoRemovedGrades()
  await page.screenshot({ path: output + '/grades-profile-reselect.png', fullPage: true })
  await gradeSelect().selectOption('4')
  await button('Lưu thay đổi').click()
  await page.reload()
  await page.getByRole('heading', { name: 'Hồ sơ cá nhân', exact: true }).waitFor()
  assert.equal(await gradeSelect().inputValue(), '4')
  record('legacy_profile_requires_valid_reselection_and_preserves_auth')

  await page.goto(origin + '/ai-tutor')
  await idleChat()
  await button('Phiên mới').click()
  await idleChat()
  const question = 'Kiểm tra gia sư sau khi chọn lớp 4.'
  await field('Tin nhắn gửi gia sư AI').fill(question)
  await button('Gửi').click()
  await field('Lịch sử trò chuyện').getByText('Phản hồi thử nghiệm', { exact: true }).waitFor()
  await page.reload()
  await field('Lịch sử trò chuyện').getByText(question, { exact: true }).waitFor()
  record('ai_tutor_demo_and_history_survive_grade_migration')
  assert.deepEqual(errors, [])
  record('no_browser_runtime_errors')
  writeFileSync(output + '/grades-browser-results.json', JSON.stringify({
    status: 'passed', frontend: origin, completed_at: new Date().toISOString(),
    browser: 'Chromium (Chrome), headless', checks,
  }, null, 2) + '\n')
} finally {
  await browser.close()
}
