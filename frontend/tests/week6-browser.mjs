// Native PostgreSQL fixture only. Never targets a remote service.
import assert from 'node:assert/strict'
import { randomUUID, randomBytes } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { join } from 'node:path'

const require = createRequire(new URL('../../backend/tests/package.json', import.meta.url))
const { chromium } = require('playwright')
assert.equal(process.env.WEEK6_LOCAL_FIXTURE, '1')
const origin = new URL(process.env.WEEK6_FRONTEND_URL).origin
assert.equal(new URL(origin).hostname, '127.0.0.1')
const output = process.env.WEEK6_OUTPUT
mkdirSync(output, { recursive: true })
const browser = await chromium.launch({ headless: true, channel: 'chrome', args: ['--disable-background-networking'] })
const checks = []
const page = await browser.newPage({ viewport: { width: 1360, height: 1000 } })
page.setDefaultTimeout(25000)
const pageErrors = []
page.on('pageerror', error => pageErrors.push(error.message))
await page.route('**/*', route => ['127.0.0.1', 'localhost'].includes(new URL(route.request().url()).hostname)
  ? route.continue() : route.abort('blockedbyclient'))
const email = `week6-ui-${randomUUID()}@example.com`
const secondEmail = `week6-ui-${randomUUID()}@example.com`
const password = randomBytes(24).toString('base64url')
const field = label => page.getByLabel(label, { exact: true })
const button = label => page.getByRole('button', { name: label, exact: true })
const responseFor = (path, method = 'POST') => page.waitForResponse(r =>
  new URL(r.url()).pathname === '/api/v1' + path && r.request().method() === method)
async function check(name, run) {
  const start = Date.now()
  try {
    await run()
    checks.push({ name, status: 'PASS', seconds: (Date.now() - start) / 1000 })
    console.log('PASS ' + name)
  } catch (error) {
    checks.push({ name, status: 'FAIL', seconds: (Date.now() - start) / 1000, error: error.message.slice(0, 1500) })
    await page.screenshot({ path: join(output, name + '.png'), fullPage: true }).catch(() => {})
    console.log('FAIL ' + name + ': ' + error.message.slice(0, 300))
    throw error // Later checks depend on the account/session created above.
  }
}
async function register(account) {
  await page.goto(origin + '/register')
  await field('Họ và tên').fill('Học sinh kiểm thử Tuần 6')
  await field('Email').fill(account)
  await page.getByRole('combobox').selectOption('3')
  await field('Mật khẩu').fill(password)
  await field('Xác nhận mật khẩu').fill(password)
  const response = responseFor('/auth/register')
  await button('Đăng ký').click()
  return response
}
async function login(account = email) {
  await page.goto(origin + '/login')
  await field('Email').fill(account)
  await field('Mật khẩu').fill(password)
  const response = responseFor('/auth/login')
  await button('Đăng nhập').click()
  assert.equal((await response).status(), 200)
  await page.waitForURL(u => u.pathname !== '/login')
  return (await (await response).json()).access_token
}
async function logout() {
  await page.getByRole('button', { name: /^Tài khoản / }).click()
  await button('Đăng xuất').click()
  await page.waitForURL(u => u.pathname === '/login')
}
async function openChat() {
  if (await button('Mở giao diện chat').isVisible()) await button('Mở giao diện chat').click()
  await field('Tin nhắn gửi gia sư').waitFor()
  await page.waitForFunction(() => document.querySelector('[aria-label="Lịch sử trò chuyện"]')?.getAttribute('aria-busy') === 'false')
  // Session initialization renders before React writes its resumable URL.
  await page.waitForURL(url => Boolean(url.searchParams.get('session_id')))
}
let token, chatId, chatUrl, chatText = 'Máy tính gồm những bộ phận nào?'
try {
  await check('register_login_and_api_errors', async () => {
    await page.goto(origin + '/ai-tutor')
    await page.waitForURL(u => u.pathname === '/login')
    assert.equal((await register(email)).status(), 201)
    await page.waitForURL(u => u.pathname === '/login')
    assert.equal((await register(email)).status(), 409)
    await page.getByRole('alert').waitFor()
    await page.goto(origin + '/login')
    await field('Email').fill(email)
    await field('Mật khẩu').fill('Wrong-' + randomUUID())
    const denied = responseFor('/auth/login')
    await button('Đăng nhập').click()
    assert.equal((await denied).status(), 401)
    await page.getByRole('alert').waitFor()
    token = await login()
  })
  await check('profile_save_reload_relogin_and_account_isolation', async () => {
    await page.goto(origin + '/profile')
    // click auto-waits for the profile request and the enabled edit button.
    await button('✏️ Chỉnh sửa hồ sơ').click()
    await field('Họ và tên').fill('Học sinh đã cập nhật')
    await field('Lớp của em').selectOption('5')
    await field('Trường học').fill('Trường Tiểu học Bình Minh')
    const saved = responseFor('/profile', 'PATCH')
    await button('Lưu thay đổi').click()
    assert.equal((await saved).status(), 200)
    await page.getByText('Hồ sơ đã được lưu trên máy chủ.', { exact: true }).waitFor()
    await page.reload()
    await page.waitForFunction(() => document.querySelector('[aria-label="Trường học"]')?.value === 'Trường Tiểu học Bình Minh')
    assert.equal(await field('Họ và tên').inputValue(), 'Học sinh đã cập nhật')
    await logout(); token = await login()
    await page.goto(origin + '/profile')
    await page.waitForFunction(() => document.querySelector('[aria-label="Trường học"]')?.value === 'Trường Tiểu học Bình Minh')
    assert.equal(await field('Lớp của em').inputValue(), '5')
    assert.equal(await field('Trường học').inputValue(), 'Trường Tiểu học Bình Minh')
    await logout()
    assert.equal((await register(secondEmail)).status(), 201)
    token = await login(secondEmail)
    await page.goto(origin + '/profile')
    await button('✏️ Chỉnh sửa hồ sơ').click()
    assert.equal(await field('Trường học').inputValue(), '')
    await logout(); token = await login()
  })
  await check('workbook_progress_ui_reload_and_account_isolation', async () => {
    for (const [scope, prefix, answer] of [
      ['3/CD/A3-B1', '1433dc26', { selected: ['2'] }],
      ['5/CD/E-B1', 'e6c708ef', { text: 'Em đã thực hành soạn thảo và lưu tệp.' }],
    ]) {
      const headers = { Authorization: 'Bearer ' + token }
      const list = await page.request.get(origin + '/api/v1/workbook/lessons/' + scope, { headers })
      assert.equal(list.status(), 200)
      const question = (await list.json()).find(q => q.id.startsWith(prefix))
      const saved = await page.request.post(origin + `/api/v1/workbook/questions/${question.id}/events`, { headers, data: {
        event_id: randomUUID(), revision: question.revision, expected_version: 0, action: 'submit', ...answer,
      } })
      assert.equal(saved.status(), 200, await saved.text())
    }
    await page.goto(origin + '/progress')
    await page.getByRole('heading', { name: 'Các bài em đã làm' }).waitFor()
    const result = index => page.locator('section[aria-label="Kết quả bài làm"] article').nth(index).locator('p').last()
    assert.equal(await result(0).textContent(), '2')
    assert.equal(await result(1).textContent(), '1')
    assert.equal(await result(3).textContent(), '1')
    await page.reload()
    await page.getByRole('heading', { name: 'Các bài em đã làm' }).waitFor()
    await page.screenshot({ path: join(output, 'progress.png'), fullPage: true })
    await logout(); token = await login(secondEmail)
    await page.goto(origin + '/progress')
    await page.getByText(/Em chưa có bài làm được lưu/).waitFor()
    await logout(); token = await login()
    await page.goto(origin + '/progress')
    await page.getByRole('heading', { name: 'Các bài em đã làm' }).waitFor()
    assert.equal(await result(0).textContent(), '2')
  })
  await check('practice_resume_from_progress_after_relogin_without_browser_cache', async () => {
    const lessonId = '91ebfa59-e661-5c7f-90db-696b8e6a781b'
    const title = 'Phiên luyện tập khôi phục'
    const headers = { Authorization: 'Bearer ' + token }
    const created = await page.request.post(origin + '/api/v1/week6/sessions', { headers, data: {
      mode: 'practice', current_lesson_id: lessonId, title,
      tutor_config: { contract_version: 'week6.v1', client_session_id: randomUUID() },
    } })
    assert.equal(created.status(), 201, await created.text())
    const state = await created.json()
    const started = await page.request.post(origin + `/api/v1/week6/sessions/${state.session_id}/events`, { headers, data: {
      contract_version: 'week6.v1', client_event_id: randomUUID(), expected_state_version: state.state_version,
      action: 'practice_start',
    } })
    assert.equal(started.status(), 200, await started.text())
    const first = (await started.json()).state_after.learning.current_session_exercise_id
    assert.ok(first)
    await logout()
    await page.evaluate(() => sessionStorage.clear())
    token = await login()
    await page.goto(origin + '/progress')
    await page.getByRole('link', { name: title, exact: true }).click()
    await button('Gửi câu trả lời').waitFor()
    assert.equal(new URL(page.url()).searchParams.get('session_id'), state.session_id)
    await page.reload()
    await button('Gửi câu trả lời').waitFor()
    const restored = await page.request.get(origin + `/api/v1/week6/sessions/${state.session_id}`, {
      headers: { Authorization: 'Bearer ' + token },
    })
    assert.equal((await restored.json()).learning.current_session_exercise_id, first)
    await logout(); token = await login(secondEmail)
    await page.goto(origin + '/progress')
    await page.getByText('Em chưa mở phiên luyện tập A1–B1 riêng.', { exact: true }).waitFor()
    assert.equal(await page.getByRole('link', { name: title, exact: true }).count(), 0)
    const denied = await page.request.get(origin + `/api/v1/week6/sessions/${state.session_id}`, {
      headers: { Authorization: 'Bearer ' + token },
    })
    assert.ok([403, 404].includes(denied.status()))
    await logout(); token = await login()
  })
  if (existsSync(join(output, 'rag-probes.json'))) {
    for (const probe of JSON.parse(readFileSync(join(output, 'rag-probes.json'), 'utf8'))) {
      await check(`main_api_rag_${probe.grade_level}_${probe.series_code}`, async () => {
        const headers = { Authorization: 'Bearer ' + token }
        const created = await page.request.post(origin + '/api/v1/week6/sessions', { headers, data: {
          mode: 'free_chat', tutor_config: { contract_version: 'week6.v1', client_session_id: randomUUID(),
            context: { grade_level: probe.grade_level, series_code: probe.series_code } },
        } })
        assert.equal(created.status(), 201, await created.text())
        const state = await created.json()
        const url = origin + `/api/v1/week6/sessions/${state.session_id}/events`
        const data = { contract_version: 'week6.v1', client_event_id: randomUUID(),
          expected_state_version: state.state_version, action: 'chat', content: probe.question }
        const result = await page.request.post(url, { headers, data })
        assert.equal(result.status(), 200, await result.text())
        const answer = await result.json()
        assert.equal(answer.reply_mode, 'mock', JSON.stringify(answer.messages.at(-1).tutor))
        const message = answer.messages.at(-1)
        assert.equal(message.is_demo, true)
        assert.equal(message.tutor.status, 'success')
        assert.ok(message.tutor.source_refs.length > 0)
        assert.ok(message.tutor.source_refs.every(ref => probe.allowed_ids.includes(ref.chunk_id)))
        const replay = await (await page.request.post(url, { headers, data })).json()
        assert.equal(replay.event.replayed, true)
        assert.deepEqual(replay.messages, answer.messages)
      })
      await check(`selected_lesson_rag_${probe.grade_level}_${probe.series_code}`, async () => {
        const headers = { Authorization: 'Bearer ' + token }
        await page.goto(origin + `/lessons/${probe.grade_level}/${probe.series_code}/${probe.lesson_code}`)
        const creation = responseFor('/week6/sessions')
        await button('Hỏi Tí Bot').click()
        const created = await creation
        assert.equal(created.status(), 201, await created.text())
        const state = await created.json()
        assert.equal(state.context.lesson_code, probe.lesson_code)
        await field('Tin nhắn gửi gia sư').fill(probe.question)
        const sent = responseFor(`/week6/sessions/${state.session_id}/events`)
        await button('Gửi').click()
        const result = await sent
        assert.equal(result.status(), 200, await result.text())
        const answer = await result.json()
        const message = answer.messages.at(-1)
        assert.equal(message.tutor.status, 'success', JSON.stringify(message.tutor))
        assert.ok(message.tutor.source_refs.length > 0)
        assert.ok(message.tutor.source_refs.every(ref => probe.lesson_ids.includes(ref.chunk_id)))
        await page.getByRole('list', { name: 'Nguồn tham khảo' }).first().waitFor()
        const guidance = responseFor(`/week6/sessions/${state.session_id}/events`)
        await button('Giải thích bài').click()
        const guided = await (await guidance).json()
        assert.equal(guided.messages.at(-1).tutor.status, 'success')
        assert.ok(guided.messages.at(-1).tutor.source_refs.every(ref => probe.lesson_ids.includes(ref.chunk_id)))
        await page.reload()
        await field('Tin nhắn gửi gia sư').waitFor()
        await page.getByRole('list', { name: 'Nguồn tham khảo' }).first().waitFor()
        await page.getByText(new RegExp(`Ngữ cảnh hiện tại:.*Bài ${probe.lesson_code}`)).waitFor()
        const restored = await (await page.request.get(origin + `/api/v1/week6/sessions/${state.session_id}`, { headers })).json()
        assert.equal(restored.context.lesson_code, probe.lesson_code)
      })
    }
  }
  await check('free_chat_create_context_send_receive', async () => {
    await page.goto(origin + '/ai-tutor')
    await openChat()
    chatId = new URL(page.url()).searchParams.get('session_id')
    assert.ok(chatId)
    const context = responseFor(`/week6/sessions/${chatId}/events`)
    await button('Cập nhật ngữ cảnh').click()
    assert.equal((await context).status(), 200)
    await field('Tin nhắn gửi gia sư').fill(chatText)
    const response = responseFor(`/week6/sessions/${chatId}/events`)
    await button('Gửi').click()
    const payload = await (await response).json()
    assert.equal(payload.reply_mode, 'mock')
    assert.ok(payload.messages.some(m => m.role === 'assistant' && m.is_demo))
    assert.ok(payload.messages.at(-1).tutor.source_refs.length > 0)
    await field('Lịch sử trò chuyện').getByText(chatText, { exact: true }).waitFor()
    chatUrl = page.url()
  })
  await check('free_chat_fake_provider_label', async () => {
    await field('Lịch sử trò chuyện').getByText('Phản hồi thử nghiệm', { exact: true }).first().waitFor({ timeout: 3000 })
  })
  await check('free_chat_f5_restores_week6_view', async () => {
    await page.reload()
    await field('Tin nhắn gửi gia sư').waitFor({ timeout: 5000 })
    await field('Lịch sử trò chuyện').getByText(chatText, { exact: true }).waitFor()
    assert.equal(new URL(page.url()).searchParams.get('session_id'), chatId)
  })
  await check('free_chat_recovers_history_without_browser_cache', async () => {
    await page.evaluate(() => {
      for (const key of Object.keys(sessionStorage)) if (key.startsWith('week6.')) sessionStorage.removeItem(key)
    })
    await page.goto(chatUrl)
    await openChat()
    await field('Lịch sử trò chuyện').getByText(chatText, { exact: true }).waitFor({ timeout: 5000 })
  })
  await check('lesson_catalog_and_action', async () => {
    await page.goto(origin + '/lessons/computer-parts')
    await field('Bài học trong danh mục Backend (lớp 3)').selectOption('91ebfa59-e661-5c7f-90db-696b8e6a781b')
    const explain = page.getByRole('button', { name: /Thiết bị ra là gì/ })
    await explain.waitFor()
    const response = page.waitForResponse(r => r.url().includes('/week6/sessions/') && r.url().endsWith('/events'))
    await explain.click()
    const result = await (await response).json()
    assert.equal(result.reply_mode, 'mock')
    assert.equal(result.state_after.mode, 'lesson')
    assert.ok(result.messages.at(-1).tutor)
    assert.equal(result.messages.at(-1).tutor.status, 'success')
    assert.ok(result.messages.at(-1).tutor.source_refs.length > 0)
  })
  if (existsSync(join(output, 'study-probes.json'))) {
    const probes = JSON.parse(readFileSync(join(output, 'study-probes.json'), 'utf8'))
    await check('all_131_lessons_have_scoped_pgvector_evidence_through_main_api', async () => {
      const completed = []
      for (const probe of probes) {
        const headers = { Authorization: 'Bearer ' + token }
        const created = await page.request.post(origin + '/api/v1/week6/sessions', { headers, data: {
          mode: 'free_chat', tutor_config: { contract_version: 'week6.v1', client_session_id: randomUUID(),
            context: { grade_level: probe.grade_level, series_code: probe.series_code, lesson_code: probe.lesson_code } },
        } })
        assert.equal(created.status(), 201, await created.text())
        const state = await created.json()
        const result = await page.request.post(origin + `/api/v1/week6/sessions/${state.session_id}/events`, { headers, data: {
          contract_version: 'week6.v1', client_event_id: randomUUID(), expected_state_version: state.state_version,
          action: 'chat', content: probe.question,
        } })
        assert.equal(result.status(), 200, await result.text())
        const answer = await result.json()
        const message = answer.messages.at(-1)
        const scope = `${probe.grade_level}/${probe.series_code}/${probe.lesson_code}`
        assert.equal(message.tutor.status, 'success', scope + ': ' + JSON.stringify(message.tutor))
        assert.equal(message.is_demo, true)
        assert.ok(message.tutor.source_refs.length > 0, scope)
        assert.ok(message.tutor.source_refs.every(ref => probe.allowed_ids.includes(ref.chunk_id)), scope)
        completed.push({ scope, source_refs: message.tutor.source_refs, status: 'PASS' })
        writeFileSync(join(output, 'study-coverage-results.json'), JSON.stringify(completed, null, 2))
      }
      assert.equal(completed.length, 131)
    })
  }
  assert.equal(pageErrors.length, 0, pageErrors.join('\n'))
} catch (error) {
  if (!checks.some(c => c.status === 'FAIL')) checks.push({ name: 'browser_execution', status: 'FAIL', error: error.message.slice(0, 1500), seconds: 0 })
} finally {
  await page.screenshot({ path: join(output, 'final.png'), fullPage: true }).catch(() => {})
  await browser.close()
  writeFileSync(join(output, 'browser-results.json'), JSON.stringify({ checks, pageErrors }, null, 2) + '\n')
  const escape = s => String(s).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('"', '&quot;')
  writeFileSync(join(output, 'browser-junit.xml'), `<?xml version="1.0" encoding="UTF-8"?><testsuites><testsuite name="week6-browser" tests="${checks.length}" failures="${checks.filter(c => c.status !== 'PASS').length}" errors="0" skipped="0">${checks.map(c => `<testcase classname="week6.e2e" name="${c.name}" time="${c.seconds}">${c.status === 'PASS' ? '' : `<failure message="${escape(c.error)}"/>`}</testcase>`).join('')}</testsuite></testsuites>`)
}
process.exitCode = checks.some(c => c.status !== 'PASS') ? 1 : 0
