// E2E phía học sinh: quá trình học một bài — xem kiến thức, hỏi gia sư trong bài, vở bài tập,
// luyện tập trắc nghiệm cùng Tí Bot, trang kết quả. API giả lập có trạng thái (_student-mock.mjs).
import { assert, expectPath, lastCall, loggedIn, origin, suite } from './_lib.mjs'

const LESSON = '/learn/lesson-a1-1'
const WB_SUBMIT = 'POST /workbook/lessons/3/CD/A1-B1/submit'

async function student(context, page, { practice = false } = {}) {
  const ctx = await loggedIn(context, page)
  if (practice) { ctx.api.practiceReady = true; ctx.api.practiceCurriculum = true }
  return ctx
}
const go = (page, path) => page.goto(origin + path, { waitUntil: 'domcontentloaded' })
const counter = (page, text) => page.getByText(text, { exact: true })

/** Trả lời cả 6 câu vở bài tập A1-B1; wrong=true thì câu 1 chọn sai. */
async function answerWorkbook(page, { wrong = false } = {}) {
  const nav = page.getByRole('navigation', { name: 'Chọn câu hỏi' })
  const open = (n) => nav.getByRole('button', { name: String(n), exact: true }).click()
  await open(1); await page.getByRole('radio', { name: wrong ? /Loa/ : /Chuột/ }).check()
  await open(2); await page.getByRole('checkbox', { name: /Bàn phím/ }).check(); await page.getByRole('checkbox', { name: /Chuột/ }).check()
  await open(3); await page.locator('li').filter({ hasText: 'Nhấn nút nguồn' }).getByRole('button', { name: 'Đưa lên' }).click()
  await open(4); await page.getByLabel('Bàn phím', { exact: true }).selectOption({ label: 'Nhập chữ' }); await page.getByLabel('Màn hình', { exact: true }).selectOption({ label: 'Hiển thị hình' })
  await open(5); await page.getByLabel('Thiết bị có các phím chữ').fill('  Bàn Phím ')
  await open(6); await page.getByLabel('Bài làm của em').fill('Nhà em có máy tính để bàn.')
}

process.exitCode = await suite('student-study', (check) => {
  /* ---------- Xem kiến thức ---------- */
  check('E2E-ST-01', 'Xem kiến thức: hiện nội dung soạn sẵn; "Quay lại chủ đề" về đúng chủ đề', async ({ page, context }) => {
    await student(context, page)
    await go(page, LESSON)
    await page.getByRole('heading', { name: 'Ghi nhớ' }).waitFor()
    await page.getByText('màn hình', { exact: true }).first().waitFor()
    await page.getByRole('button', { name: /Quay lại chủ đề/ }).click()
    await page.waitForURL((url) => url.pathname === '/lessons/3/A1')
  })

  check('E2E-ST-02', 'Bài chưa có nội dung → thông báo "chưa được cập nhật", vẫn vào làm bài được', async ({ page, context }) => {
    await student(context, page)
    await page.route('**/api/v1/curriculum/3/CD/A1-B1', (route) => route.fulfill({ status: 200, contentType: 'application/json',
      body: JSON.stringify({ grade_level: 3, series_code: 'CD', lesson_code: 'A1-B1', topic_code: 'A1', title: 'x', section_count: 0, practice_lesson_id: null, workbook_question_count: 0, workbook_auto_count: 0, workbook_source_kind: 'VBT', page_start: null, page_end: null, document_url: null, cover_image_url: null, sections: [], content_md: null }) }))
    await go(page, LESSON)
    await page.getByText('Nội dung bài học chưa được cập nhật').waitFor()
    await page.getByRole('button', { name: /Em sẵn sàng làm bài/ }).click()
    await expectPath(page, `${LESSON}/practice`)
  })

  check('E2E-ST-03', 'Hỏi gia sư trong bài: mở khung chat, gửi câu hỏi → có trả lời; ngữ cảnh đúng lớp và bộ sách', async ({ page, context }) => {
    const { api } = await student(context, page)
    await go(page, LESSON)
    await page.getByRole('button', { name: /Tìm hiểu thêm với gia sư/ }).click()
    const chat = page.getByRole('complementary').filter({ has: page.getByRole('heading', { name: 'Tí Bot' }) })
    await chat.getByText(/Hôm nay mình cùng học “Các thành phần của máy tính”/).waitFor()
    await chat.getByLabel('Câu hỏi gửi Tí Bot').fill('Chuột dùng để làm gì?')
    await chat.getByRole('button', { name: 'Gửi' }).click()
    await chat.getByText('Tí Bot trả lời: Chuột dùng để làm gì?').waitFor()
    const events = api.calls.filter((c) => c.method === 'POST' && /\/events$/.test(c.path)).map((c) => c.body)
    const context_ = events.find((e) => e.action === 'set_context')
    assert.deepEqual(context_.context, { grade_level: 3, series_code: 'CD' })
    assert.equal(events.at(-1).content, 'Chuột dùng để làm gì?')
    await page.getByRole('button', { name: 'Ẩn khung gia sư' }).click()
    assert.equal(await chat.count(), 0)
  })

  /* ---------- Vở bài tập ---------- */
  check('E2E-ST-04', 'Vở bài tập: bài chưa có câu → thông báo thân thiện', async ({ page, context }) => {
    await student(context, page)
    await go(page, '/learn/lesson-a1-2/workbook')
    await page.getByText('Bài này chưa có câu hỏi vở bài tập trên web').waitFor()
  })

  check('E2E-ST-04b', 'Vở bài tập: bài chưa có câu → thẻ "Luyện vở bài tập" bị khóa ở trang luyện tập', async ({ page, context }) => {
    await student(context, page)
    await go(page, '/learn/lesson-a1-2/practice')
    await page.getByText('Bài này chưa có câu hỏi vở bài tập.', { exact: false }).waitFor()
    assert.equal(await page.getByRole('link', { name: /Luyện vở bài tập/ }).count(), 0)
  })

  check('E2E-ST-05','Vở bài tập: nút Nộp bài khóa tới khi trả lời đủ; làm đúng cả 6 dạng câu → chấm đúng, xem lời giải', async ({ page, context }) => {
    const { api } = await student(context, page)
    await go(page, `${LESSON}/practice`)
    await page.getByRole('link', { name: /Luyện vở bài tập/ }).click()
    await expectPath(page, `${LESSON}/workbook`)
    // Câu sắp xếp có sẵn thứ tự ban đầu nên được tính là "đã trả lời" ngay khi mở (xem Lưu ý trong tài liệu).
    await counter(page, 'Đã trả lời 1/6').waitFor()
    const submit = page.getByRole('button', { name: 'Nộp bài' })
    assert.ok(await submit.isDisabled())
    await answerWorkbook(page)
    await counter(page, 'Đã trả lời 6/6').waitFor()
    await submit.click()
    await counter(page, 'Đã nộp bài').waitFor()
    // 5 câu chấm theo đáp án + câu tự luận do Tí Bot chấm ngay sau khi nộp.
    await counter(page, 'Đúng 6').waitFor()
    await page.getByText('✅ Bài đã nộp. Có 5/6 câu có lời giải để xem.').waitFor()
    await page.getByText('🤖 Tí Bot đã chấm 1/1 câu tự luận.').waitFor()

    const answers = Object.fromEntries(lastCall(api, 'POST', '/workbook/lessons/3/CD/A1-B1/submit').body.answers.map((a) => [a.question_id, a]))
    assert.deepEqual(answers['wb-q3'].selected, ['S1', 'S2', 'S3'])
    assert.deepEqual(answers['wb-q4'].selected.sort(), ['m1', 'm4'])
    assert.equal(answers['wb-q6'].text, 'Nhà em có máy tính để bàn.')

    // Câu đang mở là câu 6 (tự luận): Tí Bot chấm điểm và nhận xét.
    await page.getByText('🤖 Tí Bot chấm: 9/10 điểm — Đúng rồi, em giỏi lắm!').waitFor()
    await page.getByText('Em trả lời đúng ý chính.').waitFor()
    assert.equal(lastCall(api, 'POST', '/workbook/questions/wb-q6/ai-grade') !== undefined, true)
    await page.getByRole('navigation', { name: 'Chọn câu hỏi' }).getByRole('button', { name: '1', exact: true }).click()
    await page.getByText('🎉 Đúng rồi, em giỏi lắm!').waitFor()
    await page.getByRole('button', { name: '💡 Xem lời giải' }).click()
    await page.getByRole('region', { name: 'Lời giải' }).getByText('Chuột dùng để di chuyển con trỏ.').waitFor()
    assert.ok(await page.getByRole('radio', { name: /Chuột/ }).isDisabled(), 'Đã nộp thì không sửa được')
  })

  check('E2E-ST-05b', 'Vở bài tập: Tí Bot chưa chấm được câu tự luận → báo lỗi, bấm "chấm lại" thì có điểm; tải lại không chấm lần nữa', async ({ page, context }) => {
    const { api } = await student(context, page)
    api.student.fail.set('POST /workbook/questions/wb-q6/ai-grade', 503)
    await go(page, `${LESSON}/workbook`)
    await answerWorkbook(page)
    await page.getByRole('button', { name: 'Nộp bài' }).click()
    await page.getByText('📝 Đã lưu bài làm. Tí Bot chưa chấm được câu này.').waitFor()
    await page.getByText('🤖 Tí Bot đã chấm 0/1 câu tự luận — em chờ một chút nhé.').waitFor()
    api.student.fail.clear()
    await page.getByRole('button', { name: '🤖 Nhờ Tí Bot chấm lại' }).click()
    await page.getByText('🤖 Tí Bot chấm: 9/10 điểm — Đúng rồi, em giỏi lắm!').waitFor()
    const calls = () => api.calls.filter((call) => call.method === 'POST' && call.path === '/workbook/questions/wb-q6/ai-grade').length
    const before = calls()
    await page.reload({ waitUntil: 'domcontentloaded' })
    await page.getByRole('navigation', { name: 'Chọn câu hỏi' }).getByRole('button', { name: '6', exact: true }).click()
    await page.getByText('🤖 Tí Bot chấm: 9/10 điểm — Đúng rồi, em giỏi lắm!').waitFor()
    assert.equal(calls(), before, 'Đã chấm rồi thì không gọi AI nữa')
  })

  check('E2E-ST-06', 'Vở bài tập: làm sai → "Chưa đúng"; tải lại trang vẫn giữ bài đã nộp', async ({ page, context }) => {
    await student(context, page)
    await go(page, `${LESSON}/workbook`)
    await answerWorkbook(page, { wrong: true })
    await page.getByRole('button', { name: 'Nộp bài' }).click()
    await counter(page, 'Đúng 5').waitFor() // 4 câu đúng theo đáp án + câu tự luận Tí Bot chấm đúng
    await page.reload({ waitUntil: 'domcontentloaded' })
    await counter(page, 'Đã nộp bài').waitFor()
    await page.getByRole('navigation', { name: 'Chọn câu hỏi' }).getByRole('button', { name: '1', exact: true }).click()
    await page.getByText('🤔 Chưa đúng. Em hãy xem lời giải để hiểu câu này nhé.').waitFor()
    assert.ok(await page.getByRole('radio', { name: /Loa/ }).isChecked(), 'Giữ đáp án em đã chọn')
  })

  check('E2E-ST-07', 'Vở bài tập: nộp lỗi 500 → báo lỗi, bài làm còn nguyên, kiểm tra lại thì nộp được', async ({ page, context }) => {
    const { api } = await student(context, page)
    api.student.fail.set(WB_SUBMIT, 500)
    await go(page, `${LESSON}/workbook`)
    await answerWorkbook(page)
    await page.getByRole('button', { name: 'Nộp bài' }).click()
    await page.getByRole('alert').filter({ hasText: 'Máy chủ gặp sự cố' }).waitFor()
    await counter(page, 'Đã trả lời 6/6').waitFor()
    // Lỗi 5xx có thể máy chủ đã lưu: khóa "Nộp bài", chỉ cho kiểm tra lại (gửi lại cùng event_id).
    assert.ok(await page.getByRole('button', { name: 'Nộp bài' }).isDisabled())
    api.student.fail.clear()
    await page.getByRole('button', { name: 'Kiểm tra lại bài đã gửi' }).click()
    await counter(page, 'Đã nộp bài').waitFor()
  })

  check('E2E-ST-08', 'Vở bài tập: mất mạng khi nộp → không nộp trùng, có nút "Kiểm tra lại bài đã gửi"', async ({ page, context }) => {
    const { api } = await student(context, page)
    api.student.fail.set(WB_SUBMIT, 'offline')
    await go(page, `${LESSON}/workbook`)
    await answerWorkbook(page)
    await page.getByRole('button', { name: 'Nộp bài' }).click()
    const recheck = page.getByRole('button', { name: 'Kiểm tra lại bài đã gửi' })
    await recheck.waitFor()
    assert.ok(await page.getByRole('button', { name: 'Nộp bài' }).isDisabled())
    const firstId = lastCall(api, 'POST', '/workbook/lessons/3/CD/A1-B1/submit').body.event_id
    api.student.fail.clear()
    await recheck.click()
    await counter(page, 'Đã nộp bài').waitFor()
    assert.equal(lastCall(api, 'POST', '/workbook/lessons/3/CD/A1-B1/submit').body.event_id, firstId, 'Gửi lại cùng event_id để máy chủ nhận ra')
  })

  check('E2E-ST-09', 'Làm hết vở bài tập → bài hiện "✓ Đã học" ở trang chủ đề', async ({ page, context }) => {
    await student(context, page)
    await go(page, `${LESSON}/workbook`)
    await answerWorkbook(page)
    await page.getByRole('button', { name: 'Nộp bài' }).click()
    await counter(page, 'Đã nộp bài').waitFor()
    await go(page, '/lessons/3/A1')
    await page.getByText('Đã học 1/2 bài').waitFor()
    await page.locator('li, article, a').filter({ hasText: 'Các thành phần của máy tính' }).getByText('✓ Đã học').first().waitFor()
  })

  /* ---------- Luyện tập trắc nghiệm cùng Tí Bot ---------- */
  check('E2E-ST-10', 'Luyện tập: học bài → bắt đầu → sai rồi đúng (mở gợi ý) → đủ 3 câu → trang kết quả', async ({ page, context }) => {
    const { api } = await student(context, page, { practice: true })
    await go(page, LESSON)
    await page.getByRole('button', { name: /Em sẵn sàng làm bài/ }).click()
    await expectPath(page, `${LESSON}/practice`)
    await page.getByRole('button', { name: 'Bắt đầu luyện tập' }).click()
    await expectPath(page, `${LESSON}/practice/play`)

    // Câu 1: chưa mở gợi ý nào; sai lần 1 → mở mức 1, sai lần 2 → mở mức 2 (mức 3 vẫn khóa);
    // chọn đúng → đáp án + giải thích.
    await page.getByText('Câu 1', { exact: true }).waitFor()
    const hints = page.getByRole('region', { name: 'Gợi ý' })
    for (const level of [1, 2, 3]) await hints.getByText(`🔒 Mở khi em trả lời sai lần ${level}`).waitFor()
    await page.getByRole('radio', { name: /Chuột/ }).click()
    await page.getByText('Chưa đúng rồi, em thử suy nghĩ thêm nhé.').waitFor()
    await hints.getByText('Gợi ý mức 1: Nhìn kỹ các lựa chọn.').waitFor()
    assert.equal(await hints.getByText('Gợi ý mức 2: Nghĩ xem em dùng nó thế nào.').count(), 0)
    await page.getByRole('radio', { name: /Loa/ }).and(page.locator(':enabled')).click()
    await hints.getByText('Gợi ý mức 2: Nghĩ xem em dùng nó thế nào.').waitFor()
    await hints.getByText('🔒 Mở khi em trả lời sai lần 3').waitFor()
    await page.getByRole('radio', { name: /Bàn phím/ }).and(page.locator(':enabled')).click()
    await page.getByText('Chính xác! Em giỏi lắm!').waitFor()
    await page.getByText('B. Bàn phím').waitFor()
    await page.getByText('Bàn phím có các phím chữ để gõ.').waitFor()
    await page.getByRole('button', { name: /Câu tiếp theo/ }).click()

    // Câu 2: đúng / sai, đúng ngay.
    await page.getByText('Câu 2', { exact: true }).waitFor()
    await page.getByRole('button', { name: /Đúng/ }).and(page.locator(':enabled')).first().click()
    await page.getByText('Chính xác! Em giỏi lắm!').waitFor()
    await page.getByRole('button', { name: /Câu tiếp theo/ }).click()

    // Câu 3: sắp xếp, phải bấm "Gửi câu trả lời".
    await page.getByText('Câu 3', { exact: true }).waitFor()
    await page.locator('div').filter({ hasText: /^2Bấm nút Start/ }).getByRole('button', { name: 'Lên' }).click()
    await page.getByRole('button', { name: 'Gửi câu trả lời' }).click()

    await page.waitForURL((url) => url.pathname === `${LESSON}/practice/result`)
    await page.getByText('Làm tốt lắm!').waitFor()
    const stat = (label) => page.locator('article').filter({ hasText: label }).locator('p').first()
    assert.match(await stat('Đã hoàn thành').textContent(), /^3/)
    assert.match(await stat('Đúng ngay lần đầu').textContent(), /^2/)
    assert.match(await stat('Đúng sau khi thử lại').textContent(), /^1/)
    assert.match(await stat('Số lần trả lời').textContent(), /^5/)  // câu 1 sai 2 lần rồi đúng
    assert.equal(await page.getByRole('progressbar', { name: 'Tỉ lệ đúng ngay lần đầu' }).getAttribute('aria-valuenow'), '67')
    const answers = api.calls.filter((c) => c.body?.action === 'submit_answer').map((c) => c.body.student_answer)
    assert.deepEqual(answers.at(-1), { kind: 'ordering', item_ids: ['S1', 'S2', 'S3'] })

    // Các nút ở trang kết quả
    await page.getByRole('link', { name: /Xem tiến độ/ }).click()
    await expectPath(page, '/progress')
  })

  check('E2E-ST-11', 'Luyện tập dở dang: tiến độ ghi "Đang học 1/3 câu", mở lại tiếp tục đúng câu đang làm', async ({ page, context }) => {
    await student(context, page, { practice: true })
    await go(page, `${LESSON}/practice`)
    await page.getByRole('button', { name: 'Bắt đầu luyện tập' }).click()
    await page.getByText('Câu 1', { exact: true }).waitFor()
    await page.getByRole('radio', { name: /Bàn phím/ }).click()
    await page.getByRole('button', { name: /Câu tiếp theo/ }).waitFor()

    await go(page, '/progress')
    const item = page.getByRole('link', { name: /Luyện tập: Các thành phần của máy tính/ })
    await item.getByText(/1\/3 câu/).waitFor()
    await item.getByText('Đang học').waitFor()
    await item.click()
    await page.waitForURL((url) => url.pathname === `${LESSON}/practice/play`)
    await page.getByText('✅ Đã xong 1/3 câu').waitFor()
    await page.getByRole('button', { name: /Câu tiếp theo/ }).click()
    await page.getByText('Câu 2', { exact: true }).waitFor()
  })

  check('E2E-ST-10b', 'Luyện tập khi máy chủ chậm: bấm là biết đúng/sai và mở gợi ý ngay, máy chủ lưu ngầm phía sau', async ({ page, context }) => {
    const { api } = await student(context, page, { practice: true })
    await go(page, `${LESSON}/practice`)
    await page.getByRole('button', { name: 'Bắt đầu luyện tập' }).click()
    await page.getByText('Câu 1', { exact: true }).waitFor()
    // Từ đây mỗi thao tác lưu lên máy chủ chậm 1,5 giây (như web demo lúc đông).
    await page.route('**/api/v1/week6/sessions/*/events', async (route) => { await new Promise((r) => setTimeout(r, 1500)); await route.fallback() })
    const hints = page.getByRole('region', { name: 'Gợi ý' })
    // Bấm sai: trang tự chấm, không chờ máy chủ, không còn dòng "đang chấm".
    await page.getByRole('radio', { name: /Chuột/ }).click()
    await page.getByText('Chưa đúng rồi, em thử suy nghĩ thêm nhé.').waitFor({ timeout: 500 })
    await hints.getByText('Gợi ý mức 1: Nhìn kỹ các lựa chọn.').waitFor({ timeout: 500 })
    assert.equal(await page.getByText(/đang chấm|Đang kiểm tra/).count(), 0)
    assert.equal(await page.getByRole('radio', { name: /Chuột/ }).getAttribute('aria-checked'), 'true')
    // Bấm lại đúng lựa chọn vừa sai: không tính thêm lần sai.
    await page.getByRole('radio', { name: /Chuột/ }).click()
    assert.equal(await hints.getByText('Gợi ý mức 2: Nghĩ xem em dùng nó thế nào.').count(), 0)
    // Chọn đáp án đúng khi máy chủ còn đang lưu lần sai: vẫn biết "Chính xác" ngay.
    await page.getByRole('radio', { name: /Bàn phím/ }).click()
    await page.getByText('Chính xác! Em giỏi lắm!').waitFor({ timeout: 500 })
    // Máy chủ lưu xong theo đúng thứ tự rồi mới hiện lời giải thích.
    await page.getByText('Bàn phím có các phím chữ để gõ.').waitFor({ timeout: 15000 })
    const answers = api.calls.filter((c) => c.body?.action === 'submit_answer').map((c) => c.body.student_answer.option_id)
    assert.deepEqual(answers, ['A', 'B'])
  })

  check('E2E-ST-10c', 'Luyện tập: hàng số câu — bỏ qua câu chưa làm, quay lại câu cũ, màu theo trạng thái', async ({ page, context }) => {
    const { api } = await student(context, page, { practice: true })
    await go(page, `${LESSON}/practice`)
    await page.getByRole('button', { name: 'Bắt đầu luyện tập' }).click()
    await page.getByText('Câu 1', { exact: true }).waitFor()
    const nav = page.getByRole('navigation', { name: 'Chọn câu hỏi' })
    await nav.getByRole('button', { name: 'Câu 1, chưa làm' }).waitFor()
    assert.equal(await nav.getByRole('button', { name: /^Câu 1,/ }).getAttribute('aria-current'), 'step')
    // Chưa trả lời vẫn sang được câu tiếp theo.
    await page.getByRole('button', { name: /Câu tiếp theo/ }).click()
    await page.getByText('Câu 2', { exact: true }).waitFor()
    // Câu 2 làm sai → ô số 2 thành "đang làm"; bấm số 3 để nhảy tới câu 3.
    await page.getByRole('button', { name: /Sai/ }).and(page.locator(':enabled')).first().click()
    await page.getByText('Chưa đúng rồi, em thử suy nghĩ thêm nhé.').waitFor()
    await nav.getByRole('button', { name: 'Câu 2, đang làm' }).waitFor()
    await nav.getByRole('button', { name: 'Câu 3, chưa làm' }).click()
    await page.getByText('Câu 3', { exact: true }).waitFor()
    // Quay lại câu 1 làm đúng → ô số 1 thành "đã đúng"; câu tiếp theo là câu chưa xong kế tiếp (câu 2).
    await nav.getByRole('button', { name: 'Câu 1, chưa làm' }).click()
    await page.getByText('Câu 1', { exact: true }).waitFor()
    await page.getByRole('radio', { name: /Bàn phím/ }).click()
    await nav.getByRole('button', { name: 'Câu 1, đã đúng' }).waitFor()
    await page.getByRole('button', { name: /Câu tiếp theo/ }).click()
    await page.getByText('Câu 2', { exact: true }).waitFor()
    // Câu 2 vẫn nhớ lần sai trước: gợi ý mức 1 đã mở.
    await page.getByRole('region', { name: 'Gợi ý' }).getByText('Gợi ý mức 1: Nhìn kỹ các lựa chọn.').waitFor()
    await page.getByText('✅ Đã xong 1/3 câu').waitFor()
    const moves = api.calls.filter((c) => c.body?.action === 'go_to').length
    assert.equal(moves, 4)
  })

  check('E2E-ST-10e', 'Luyện tập khi máy chủ chậm: bấm "Câu tiếp theo" → hiện "Đang mở câu 2…" tới khi mở xong, không hiện lại câu cũ', async ({ page, context }) => {
    const { api } = await student(context, page, { practice: true })
    await go(page, `${LESSON}/practice`)
    await page.getByRole('button', { name: 'Bắt đầu luyện tập' }).click()
    await page.getByText('Câu 1', { exact: true }).waitFor()
    await page.getByRole('radio', { name: /Bàn phím/ }).click()
    await page.getByText('Bàn phím có các phím chữ để gõ.').waitFor()
    await page.route('**/api/v1/week6/sessions/*/events', async (route) => { await new Promise((r) => setTimeout(r, 1500)); await route.fallback() })
    await page.getByRole('button', { name: /Câu tiếp theo/ }).click()
    await page.getByText('Đang mở câu 2…').waitFor({ timeout: 500 })
    // Giữa lúc chờ máy chủ: vẫn là màn "đang mở", không có lại Câu 1 và nút "Câu tiếp theo".
    await page.waitForTimeout(800)
    assert.equal(await page.getByText('Đang mở câu 2…').count(), 1)
    assert.equal(await page.getByText('Câu 1', { exact: true }).count(), 0)
    assert.equal(await page.getByRole('button', { name: /Câu tiếp theo/ }).count(), 0)
    await page.getByText('Câu 2', { exact: true }).waitFor({ timeout: 15000 })
    assert.equal(api.calls.filter((c) => c.body?.action === 'go_to').length, 1)
  })

  check('E2E-ST-10d', 'Luyện tập: nộp bài khi chưa làm hết → hỏi lại; Làm tiếp ở lại, Nộp bài sang trang kết quả có số câu chưa xong', async ({ page, context }) => {
    const { api } = await student(context, page, { practice: true })
    await go(page, `${LESSON}/practice`)
    await page.getByRole('button', { name: 'Bắt đầu luyện tập' }).click()
    await page.getByText('Câu 1', { exact: true }).waitFor()
    await page.getByRole('radio', { name: /Bàn phím/ }).click()
    await page.getByText('Chính xác! Em giỏi lắm!').waitFor()
    await page.getByRole('button', { name: /Nộp bài/ }).click()
    const dialog = page.getByRole('dialog', { name: 'Nộp bài' })
    await dialog.getByText(/Em còn\s*2 câu\s*chưa làm xong/).waitFor()
    await dialog.getByRole('button', { name: 'Làm tiếp' }).click()
    assert.equal(await page.getByRole('dialog').count(), 0)
    assert.equal(api.calls.filter((c) => c.body?.action === 'finish_practice').length, 0)
    await page.getByRole('button', { name: /Nộp bài/ }).click()
    await dialog.getByRole('button', { name: 'Nộp bài' }).click()
    await page.waitForURL((url) => url.pathname === `${LESSON}/practice/result`)
    const stat = (label) => page.locator('article').filter({ hasText: label }).locator('p').first()
    assert.match(await stat('Đã hoàn thành').textContent(), /^1\s*\/3/)
    assert.match(await stat('Chưa làm xong').textContent(), /^2/)
    // Câu chưa xong tính là chưa đạt: 1 câu đúng ngay / 3 câu = 33%.
    assert.equal(await page.getByRole('progressbar', { name: 'Tỉ lệ đúng ngay lần đầu' }).getAttribute('aria-valuenow'), '33')
    assert.equal(api.calls.filter((c) => c.body?.action === 'finish_practice').length, 1)
  })

  check('E2E-ST-12','Luyện tập: lỗi máy chủ khi nộp đáp án → báo lỗi; Thử lại gửi lại đáp án đã chọn', async ({ page, context }) => {
    await student(context, page, { practice: true })
    await go(page, `${LESSON}/practice`)
    await page.getByRole('button', { name: 'Bắt đầu luyện tập' }).click()
    await page.getByText('Câu 1', { exact: true }).waitFor()
    await page.getByRole('region', { name: 'Gợi ý' }).getByText('🔒 Mở khi em trả lời sai lần 1').waitFor()
    await page.route('**/api/v1/week6/sessions/*/events', (route) => route.fulfill({ status: 500, contentType: 'application/json', body: '{"detail":"boom"}' }), { times: 1 })
    await page.getByRole('radio', { name: /Bàn phím/ }).click()
    // Trang đã tự chấm "Chính xác" ngay; lỗi lưu lên máy chủ vẫn được báo để em bấm Thử lại.
    await page.getByText('Chính xác! Em giỏi lắm!').waitFor()
    const alert = page.getByRole('alert')
    await alert.waitFor()
    await alert.getByRole('button', { name: 'Thử lại' }).click()
    // Thử lại gửi lại đúng câu trả lời vừa chọn, em không phải chọn lại.
    await page.getByText('Bàn phím có các phím chữ để gõ.').waitFor()
    await page.getByText('Câu 1', { exact: true }).waitFor()
    assert.equal(await page.getByRole('alert').count(), 0)
  })

  check('E2E-ST-13', 'Trang kết quả mở không có phiên → "Chưa có kết quả luyện tập"', async ({ page, context }) => {
    await student(context, page)
    await go(page, `${LESSON}/practice/result`)
    await page.getByText('Chưa có kết quả luyện tập').waitFor()
    await page.getByRole('link', { name: /Học bài tiếp theo/ }).click()
    await page.waitForURL((url) => url.pathname === '/lessons/3/A1')
  })
})
