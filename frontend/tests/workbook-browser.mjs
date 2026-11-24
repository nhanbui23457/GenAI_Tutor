import assert from 'node:assert/strict'
import { randomUUID, randomBytes, createHash } from 'node:crypto'
import { readFileSync, writeFileSync, readdirSync } from 'node:fs'
import { createRequire } from 'node:module'
import { resolve, join } from 'node:path'
import { execFileSync } from 'node:child_process'

const root = resolve('.')
const require = createRequire(join(root, 'backend/tests/package.json'))
const { chromium } = require('playwright')
assert.equal(process.env.WEEK6_LOCAL_FIXTURE, '1')
const origin = new URL(process.env.WEEK6_FRONTEND_URL).origin
assert.equal(new URL(origin).hostname, '127.0.0.1')
const out = process.env.WEEK6_OUTPUT
function fingerprint() {
  const rows = []
  function scan(dir) { for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === '__pycache__') continue
    const path = join(dir, entry.name)
    if (entry.isDirectory()) scan(path)
    else rows.push([path.slice(root.length + 1), createHash('sha256').update(readFileSync(path)).digest('hex')])
  } }
  for (const dir of ['backend/app', 'frontend/src', 'backend/db/migrations']) scan(join(root, dir))
  return createHash('sha256').update(JSON.stringify(rows.sort())).digest('hex')
}
const source = fingerprint()
const head = execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8' }).trim()
const grading = JSON.parse(readFileSync(join(out, 'private-workbook-keys.json'), 'utf8'))
const checks = []
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--disable-background-networking'] })
const page = await browser.newPage({ viewport: { width: 1280, height: 980 } })
page.setDefaultTimeout(20000)
await page.route('**/*', route => ['localhost', '127.0.0.1'].includes(new URL(route.request().url()).hostname) ? route.continue() : route.abort())
const errors = []
page.on('pageerror', error => errors.push(error.message))
const email = `workbook-${randomUUID()}@example.com`
const password = randomBytes(24).toString('base64url')
const accountB = `workbook-other-${randomUUID()}@example.com`
const field = name => page.getByLabel(name, { exact: true })
const button = name => page.getByRole('button', { name, exact: true })
let token, all = [], firstSaved
async function api(path, body, auth = token) {
  return page.request.fetch(origin + '/api/v1' + path, { method: body ? 'POST' : 'GET',
    headers: auth ? { Authorization: 'Bearer ' + auth } : {}, data: body })
}
async function check(name, fn) {
  await fn(); checks.push({ name, status: 'PASS' }); console.log('PASS ' + name)
}
async function login(address) {
  await page.goto(origin + '/login')
  await field('Email').fill(address); await field('Mật khẩu').fill(password)
  await button('Đăng nhập').click()
  await page.waitForURL(url => url.pathname !== '/login')
  return page.evaluate(() => sessionStorage.getItem('genai-access-token'))
}
async function logout() {
  await page.getByRole('button', { name: /^Tài khoản / }).click()
  await button('Đăng xuất').click(); await page.waitForURL(url => url.pathname === '/login')
}
async function currentRows(scope) {
  const response = await api(`/workbook/lessons/${scope.join('/')}`)
  assert.equal(response.status(), 200, await response.text())
  return response.json()
}
async function selectQuestion(scope, qid) {
  const rows = await currentRows(scope)
  await page.goto(origin + `/lessons/${scope.join('/')}/workbook`)
  const index = rows.findIndex(q => q.id === qid)
  await page.getByRole('navigation', { name: 'Chọn câu hỏi' }).getByRole('button').nth(index).click()
  return rows[index]
}
try {
  await check('Registration and UI login', async () => {
    await page.goto(origin + '/register')
    await field('Họ và tên').fill('Học sinh VBT local'); await field('Email').fill(email)
    await field('Mật khẩu').fill(password); await field('Xác nhận mật khẩu').fill(password)
    await button('Đăng ký').click(); await page.waitForURL(url => url.pathname === '/login')
    token = await login(email); assert.ok(token)
  })
  for (const book of [[3, 'CD'], [3, 'CTST'], [3, 'KNTT'], [4, 'CD'], [5, 'CD']]) {
    await check(`Every VBT question renders, book ${book.join('/')}`, async () => {
      const result = await api(`/curriculum?grade_level=${book[0]}&series_code=${book[1]}`)
      assert.equal(result.status(), 200)
      const lessons = (await result.json()).filter(l => l.workbook_question_count)
      for (const lesson of lessons) {
        const scope = [...book, lesson.lesson_code]
        const rows = await currentRows(scope)
        assert.equal(rows.length, lesson.workbook_question_count)
        await page.goto(origin + `/lessons/${scope.join('/')}`)
        await page.getByRole('link', { name: /^Làm bài trong (VBT|SGK)/ }).click()
        const nav = page.getByRole('navigation', { name: 'Chọn câu hỏi' })
        await nav.waitFor()
        for (let i = 0; i < rows.length; i++) {
          await nav.getByRole('button').nth(i).click()
          await page.getByRole('heading', { name: rows[i].title, exact: true }).waitFor()
          await page.waitForFunction(() => [...document.querySelectorAll('article img')].every(img => img.complete && img.naturalWidth > 0))
          assert.equal(rows[i].progress.solution, null)
          assert.equal('answer' in rows[i], false)
          assert.equal('answer_key' in rows[i], false)
          all.push({ ...rows[i], scope })
        }
      }
    })
  }
  assert.equal(all.length, 662)
  assert.equal(all.filter(q => grading[q.id]).length, 251)
  await check('All 251 deterministic keys: wrong/correct, replay, reveal and persisted API state', async () => {
    for (const q of all.filter(q => grading[q.id])) {
      const rule = grading[q.id]
      const groups = [...new Set(rule.options.flatMap(o => o.group ? [o.group] : []))]
      const wrong = rule.mode === 'fill' ? rule.options.map(o => `${o.id}:sai`)
        : groups.length ? groups.map(group => rule.options.find(o => o.group === group && !rule.answer.includes(o.id)).id)
        : rule.mode === 'ordering' ? [...rule.answer].reverse()
        : rule.mode === 'single_choice' ? [rule.options.find(o => o.id !== rule.answer[0]).id]
        : [rule.options.find(o => !rule.answer.includes(o.id))?.id ?? rule.answer[0]]
      const path = `/workbook/questions/${q.id}/events`
      const body = { event_id: randomUUID(), revision: q.revision, expected_version: 0, action: 'submit', selected: wrong }
      let response = await api(path, body)
      assert.equal(response.status(), 200, await response.text())
      let p = (await response.json()).progress
      assert.equal(p.is_correct, false); assert.equal(p.solution, null); assert.equal(p.attempts, 1)
      response = await api(path, body); assert.equal((await response.json()).replayed, true)
      response = await api(path, { event_id: randomUUID(), revision: q.revision, expected_version: 1, action: 'reveal' })
      assert.equal(response.status(), 409)
      response = await api(path, { ...body, event_id: randomUUID(), expected_version: 1, selected: rule.answer })
      p = (await response.json()).progress; assert.equal(p.is_correct, true); assert.equal(p.solution, null)
      response = await api(path, { event_id: randomUUID(), revision: q.revision, expected_version: 2, action: 'reveal' })
      p = (await response.json()).progress; assert.ok(p.solution.text); assert.equal(p.attempts, 2)
      const restored = (await currentRows(q.scope)).find(r => r.id === q.id)
      assert.deepEqual(restored.progress, p)
      firstSaved ??= { ...q, progress: p }
    }
  })
  await check('UI single choice, multiple choice, ordering and written submissions', async () => {
    for (const prefix of ['1433dc26', '00defde4', '514b6f31', '05679273', '83af2e45', '83f4ca67', '7eb44656']) {
      const q = all.find(q => q.id.startsWith(prefix))
      const before = await selectQuestion(q.scope, q.id)
      if (q.options.some(o => o.group)) {
        for (let i = 0; i < q.options.length; i++) if (grading[q.id].answer.includes(q.options[i].id)) await page.locator('article input[type=radio]').nth(i).check()
      } else if (q.response_mode === 'single_choice') {
        await page.locator('article input[type=radio]').nth(q.options.findIndex(o => o.id === grading[q.id].answer[0])).check()
      } else if (q.response_mode === 'multiple_choice') {
        for (let i = 0; i < q.options.length; i++) await page.locator('article input[type=checkbox]').nth(i).setChecked(grading[q.id].answer.includes(q.options[i].id))
      } else {
        // Actually move a step both directions, then submit the restored order.
        const id = grading[q.id].answer[1]
        await button(`Đưa lên bước ${id}`).click(); await button(`Đưa xuống bước ${id}`).click()
      }
      await button('Nộp lại bài').click()
      await page.waitForFunction(n => document.querySelector('article [role=status]')?.textContent?.includes(`Đã lưu ${n} lượt`), before.progress.attempts + 1)
      assert.match(await page.locator('article [role=status]').innerText(), /Đúng rồi/)
    }
    const q = all.find(q => q.id.startsWith('e6c708ef'))
    await selectQuestion(q.scope, q.id)
    await field('Bài làm của em').fill('Em đã mở Word, gõ đoạn văn, sao chép và lưu tệp.')
    await button('Nộp bài').click()
    await page.getByText('Đã lưu bài làm — chưa chấm điểm.', { exact: true }).waitFor()
    await button('Xem lời giải').click(); await page.getByRole('region', { name: 'Lời giải' }).waitFor()
    await page.reload(); await page.getByRole('navigation', { name: 'Chọn câu hỏi' }).waitFor()
    const rows = await currentRows(q.scope)
    await page.getByRole('navigation', { name: 'Chọn câu hỏi' }).getByRole('button').nth(rows.findIndex(r => r.id === q.id)).click()
    assert.equal(await field('Bài làm của em').inputValue(), 'Em đã mở Word, gõ đoạn văn, sao chép và lưu tệp.')
    await page.getByRole('region', { name: 'Lời giải' }).waitFor()
    await page.screenshot({ path: join(out, 'workbook-ui.png'), fullPage: true })
  })
  await check('API error shown, successful retry and cross-account isolation after relogin', async () => {
    const route = '**/api/v1/workbook/lessons/**'
    await page.route(route, r => r.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify({ detail: { code: 'database_unavailable', message: 'Dịch vụ dữ liệu tạm thời không khả dụng.' } }) }))
    await page.reload(); await page.getByRole('alert').waitFor()
    assert.match(await page.getByRole('alert').innerText(), /không khả dụng/)
    await page.unroute(route); await button('Tải lại bài đã lưu').click()
    await page.getByRole('navigation', { name: 'Chọn câu hỏi' }).waitFor()
    await logout()
    assert.equal((await api(`/workbook/lessons/${firstSaved.scope.join('/')}`, undefined, null)).status(), 401)
    const registered = await api('/auth/register', { email: accountB, password, name: 'Tài khoản khác' }, null)
    assert.equal(registered.status(), 201)
    token = await login(accountB)
    let rows = await currentRows(firstSaved.scope)
    assert.ok(rows.every(q => q.progress.attempts === 0 && q.progress.solution === null))
    const q = rows.find(r => r.id === firstSaved.id)
    assert.equal((await api(`/workbook/questions/${q.id}/events`, { event_id: randomUUID(), revision: q.revision, expected_version: 0, action: 'reveal' })).status(), 409)
    await logout(); token = await login(email)
    rows = await currentRows(firstSaved.scope)
    assert.ok(rows.find(q => q.id === firstSaved.id).progress.attempts >= 2)
  })
  await check('Progress page reflects saved PostgreSQL answers after reload', async () => {
    const response = await api('/workbook/progress')
    assert.equal(response.status(), 200)
    const saved = await response.json()
    assert.equal(saved.totals.correct, Object.keys(grading).length)
    assert.equal(saved.totals.needs_review, 1)
    await page.goto(origin + '/progress')
    await page.getByRole('heading', { name: 'Các bài em đã làm' }).waitFor()
    await page.getByRole('link', { name: /Soạn thảo|văn bản/i }).first().waitFor()
    await page.reload()
    await page.getByRole('heading', { name: 'Các bài em đã làm' }).waitFor()
    assert.equal(await page.getByText('6 sao', { exact: true }).count(), 0)
    await page.screenshot({ path: join(out, 'progress-ui.png'), fullPage: true })
  })
  await check('No browser runtime errors', async () => assert.deepEqual(errors, []))
} catch (error) {
  checks.push({ name: 'Current browser acceptance', status: 'FAIL', error: String(error) })
  console.error(String(error))
  await page.screenshot({ path: join(out, 'workbook-failure.png'), fullPage: true }).catch(() => {})
  process.exitCode = 1
} finally {
  const stable = fingerprint() === source
  const result = { head, source_sha256: source, source_unchanged_during_run: stable, provider: 'fake',
    questions_visited: all.length, checks, status: checks.some(c => c.status !== 'PASS') || !stable ? 'FAIL' : 'PASS' }
  writeFileSync(join(out, 'workbook-browser.json'), JSON.stringify(result, null, 2))
  if (!stable) process.exitCode = 1
  await browser.close()
}
