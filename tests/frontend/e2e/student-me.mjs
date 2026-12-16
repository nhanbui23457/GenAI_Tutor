// E2E phía học sinh: Gia sư của em (/ai-tutor), Ôn luyện (/review), Tiến độ (/progress), Hồ sơ (/profile).
// Dữ liệu học tập được tạo sẵn trong API giả lập (seed*), không qua backend thật.
import { seedChat, seedPractice, seedWorkbook } from './_student-mock.mjs'
import { assert, expectPath, loggedIn, loginUi, origin, suite } from './_lib.mjs'

const go = (page, path) => page.goto(origin + path, { waitUntil: 'domcontentloaded' })
async function student(context, page) {
  const ctx = await loggedIn(context, page)
  return { ...ctx, id: ctx.user.student.id }
}
/** aria-label của ô thống kê, vd. "Câu đã luyện: 9 câu. Đã làm · 88% câu đúng" */
const stat = (page, label) => page.getByRole('region', { name: 'Thống kê tổng quan' }).getByRole('article', { name: new RegExp(`^${label}:`) }).getAttribute('aria-label')

process.exitCode = await suite('student-me', (check) => {
  /* ---------- Gia sư của em ---------- */
  check('E2E-SM-01', 'Gia sư: hơn 20 cuộc trò chuyện → hiện 20, bấm "Xem thêm" thấy cuộc cũ hơn', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    for (let i = 1; i <= 22; i += 1) seedChat(api, id, { title: `Câu hỏi số ${i}`, at: new Date(Date.UTC(2026, 11, 1, 0, i)).toISOString() })
    await go(page, '/ai-tutor')
    const history = page.getByRole('complementary', { name: 'Các cuộc trò chuyện' })
    await history.getByText('Câu hỏi số 22').waitFor()
    assert.equal(await history.getByText('Câu hỏi số 1', { exact: true }).count(), 0)
    await history.getByRole('button', { name: 'Xem thêm' }).click()
    await history.getByText('Câu hỏi số 1', { exact: true }).waitFor()
    assert.equal(await history.getByRole('button', { name: 'Xem thêm' }).count(), 0)
  })

  check('E2E-SM-02', 'Gia sư: mở lại cuộc cũ trong lịch sử → hiện đúng tin nhắn cũ', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    seedChat(api, id, { title: 'Phần mềm là gì?' })
    await go(page, '/ai-tutor')
    await page.getByRole('complementary', { name: 'Các cuộc trò chuyện' }).getByRole('button', { name: /Phần mềm là gì\?/ }).click()
    await page.getByText('Tí Bot trả lời: Phần mềm là gì?').waitFor()
  })

  check('E2E-SM-02b', 'Gia sư: mở cuộc cũ không tải lại trang; F5 khi máy chủ chậm vẫn vào ngay, không kẹt "Đang kiểm tra đăng nhập"', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    seedChat(api, id, { title: 'Phần mềm là gì?', at: '2026-12-01T00:00:00.000Z' })
    seedChat(api, id, { title: 'Internet là gì?', at: '2026-12-02T00:00:00.000Z' })
    await go(page, '/ai-tutor')
    const history = page.getByRole('complementary', { name: 'Các cuộc trò chuyện' })
    await page.getByText('Tí Bot trả lời: Internet là gì?').waitFor()
    await page.evaluate(() => { window.stayed = true })
    await history.getByRole('button', { name: /Phần mềm là gì\?/ }).click()
    await page.getByText('Tí Bot trả lời: Phần mềm là gì?').waitFor()
    assert.equal(await page.evaluate(() => window.stayed), true, 'Không tải lại cả trang')
    // Máy chủ đang "ngủ": /auth/me không trả lời. F5 vẫn hiện ngay cuộc trò chuyện đang mở.
    await page.route('**/api/v1/auth/me', () => {})
    await page.reload({ waitUntil: 'domcontentloaded' })
    await page.getByText('Tí Bot trả lời: Phần mềm là gì?').waitFor()
    assert.equal(await page.getByText('Đang kiểm tra đăng nhập…').count(), 0)
  })

  check('E2E-SM-03', 'Gia sư: tải lịch sử lỗi → báo lỗi, Thử lại tải được', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    seedChat(api, id, { title: 'Câu hỏi cũ' })
    api.student.fail.set('GET /week6/sessions', 500)
    await go(page, '/ai-tutor')
    const history = page.getByRole('complementary', { name: 'Các cuộc trò chuyện' })
    const alert = history.getByRole('alert')
    // Không tải được lịch sử: vẫn mở cuộc trò chuyện mới để em hỏi được. Chờ trang ổn định rồi mới Thử lại.
    await page.waitForURL((url) => !!url.searchParams.get('session_id'))
    await page.getByLabel('Câu hỏi gửi Tí Bot').and(page.locator(':enabled')).waitFor()
    await page.waitForLoadState('networkidle')
    await alert.waitFor()
    api.student.fail.clear()
    await alert.getByRole('button', { name: 'Thử lại' }).click()
    await history.getByText('Câu hỏi cũ').waitFor()
  })

  check('E2E-SM-04', 'Gia sư: đổi lớp ở Hồ sơ → câu hỏi mới gửi kèm lớp mới', async ({ page, context }) => {
    const { api } = await student(context, page)
    await go(page, '/profile')
    await page.getByRole('radio', { name: /Lớp 5/ }).click()
    await go(page, '/ai-tutor')
    await page.getByLabel('Câu hỏi gửi Tí Bot').fill('Mạng máy tính là gì?')
    await page.getByRole('button', { name: 'Gửi' }).click()
    await page.getByText('Tí Bot trả lời: Mạng máy tính là gì?').waitFor()
    const setContext = api.calls.filter((c) => c.body?.action === 'set_context').at(-1)
    assert.equal(setContext.body.context.grade_level, 5)
  })

  check('E2E-SM-04b', 'Gia sư: mở trang → vào cuộc trò chuyện gần nhất; tab mới đăng nhập lại cũng vậy, không tạo cuộc mới', async ({ page, context }) => {
    const { api, id, user } = await student(context, page)
    seedChat(api, id, { title: 'Câu hỏi cũ hơn', at: new Date(Date.now() - 120000).toISOString() })
    const recent = seedChat(api, id, { title: 'Câu hỏi gần nhất', at: new Date(Date.now() - 60000).toISOString() })
    for (const tab of [page, await context.newPage()]) {
      if (tab !== page) await loginUi(tab, user.email, user.password)
      await go(tab, '/ai-tutor')
      await tab.getByLabel('Cuộc trò chuyện với Tí Bot').getByText('Tí Bot trả lời: Câu hỏi gần nhất').waitFor()
      await tab.waitForURL((url) => url.searchParams.get('session_id') === recent.id)
      assert.equal(await tab.getByText('Tí Bot trả lời: Câu hỏi cũ hơn').count(), 0)
      const current = tab.getByRole('complementary', { name: 'Các cuộc trò chuyện' }).locator('[aria-current="page"]')
      await current.getByText('Câu hỏi gần nhất').waitFor()
    }
    assert.equal(api.calls.filter((c) => c.method === 'POST' && c.path === '/week6/sessions').length, 0, 'Không được tạo cuộc trò chuyện mới')
  })

  check('E2E-SM-04c', 'Gia sư: đang xem cuộc cũ, bấm menu "Gia sư của em" → về cuộc gần nhất, không lẫn tin nhắn cuộc cũ', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    seedChat(api, id, { title: 'Câu hỏi cũ hơn', at: new Date(Date.now() - 120000).toISOString() })
    const recent = seedChat(api, id, { title: 'Câu hỏi gần nhất', at: new Date(Date.now() - 60000).toISOString() })
    await go(page, '/ai-tutor')
    const chat = page.getByLabel('Cuộc trò chuyện với Tí Bot')
    await page.getByRole('complementary', { name: 'Các cuộc trò chuyện' }).getByRole('button', { name: /Câu hỏi cũ hơn/ }).click()
    await chat.getByText('Tí Bot trả lời: Câu hỏi cũ hơn').waitFor()
    await page.getByRole('link', { name: 'Gia sư của em' }).first().click()
    await chat.getByText('Tí Bot trả lời: Câu hỏi gần nhất').waitFor()
    await page.waitForURL((url) => url.searchParams.get('session_id') === recent.id)
    assert.equal(await chat.getByText('Tí Bot trả lời: Câu hỏi cũ hơn').count(), 0)
  })

  check('E2E-SM-04d', 'Gia sư: bấm "Cuộc trò chuyện mới" rồi rời đi không hỏi → mở lại vẫn vào cuộc đã hỏi, lịch sử không có mục rỗng', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    const asked = seedChat(api, id, { title: 'Câu đã hỏi' })
    await go(page, '/ai-tutor')
    const chat = page.getByLabel('Cuộc trò chuyện với Tí Bot')
    await chat.getByText('Tí Bot trả lời: Câu đã hỏi').waitFor()
    await page.getByRole('button', { name: /Cuộc trò chuyện mới/ }).click()
    await page.waitForURL((url) => !!url.searchParams.get('session_id') && url.searchParams.get('session_id') !== asked.id)
    await page.getByLabel('Câu hỏi gửi Tí Bot').and(page.locator(':enabled')).waitFor()
    assert.equal(await chat.getByText('Tí Bot trả lời: Câu đã hỏi').count(), 0, 'Cuộc mới phải là khung trống')
    await go(page, '/progress')
    await page.getByRole('link', { name: 'Gia sư của em' }).first().click()
    await chat.getByText('Tí Bot trả lời: Câu đã hỏi').waitFor()
    const items = page.getByRole('complementary', { name: 'Các cuộc trò chuyện' }).getByRole('listitem')
    assert.equal(await items.count(), 1)
    assert.equal(api.calls.filter((c) => c.method === 'POST' && c.path === '/week6/sessions').length, 1)
  })

  check('E2E-SM-04e', 'Gia sư: đổi tên cuộc trò chuyện → Lưu thì tên mới hiện và còn sau F5; Hủy/Esc không đổi; tên trống không lưu được', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    const chatSession = seedChat(api, id, { title: 'Tên cũ' })
    await go(page, '/ai-tutor')
    const history = page.getByRole('complementary', { name: 'Các cuộc trò chuyện' })
    const renames = () => api.calls.filter((c) => c.method === 'PATCH' && c.path === `/learning-sessions/${chatSession.id}/title`)
    const field = history.getByLabel('Tên mới của cuộc trò chuyện')
    // Hủy và Esc: không gửi gì, tên giữ nguyên.
    await history.getByRole('button', { name: 'Đổi tên' }).click()
    assert.equal(await field.inputValue(), 'Tên cũ')
    await field.fill('Tên bỏ đi')
    await history.getByRole('button', { name: 'Hủy' }).click()
    await history.getByRole('button', { name: 'Đổi tên' }).click()
    await field.fill('Tên bỏ đi')
    await field.press('Escape')
    await history.getByText('Tên cũ').waitFor()
    assert.equal(renames().length, 0)
    // Tên trống: nút Lưu khóa.
    await history.getByRole('button', { name: 'Đổi tên' }).click()
    await field.fill('   ')
    assert.ok(await history.getByRole('button', { name: 'Lưu' }).isDisabled())
    // Lưu tên mới.
    await field.fill('  Ôn tập bàn phím  ')
    await history.getByRole('button', { name: 'Lưu' }).click()
    await history.getByRole('button', { name: /Ôn tập bàn phím/ }).waitFor()
    assert.equal(await field.count(), 0)
    assert.equal(renames().at(-1).body.title, 'Ôn tập bàn phím')
    await page.reload()
    await history.getByRole('button', { name: /Ôn tập bàn phím/ }).waitFor()
    // Tin nhắn của cuộc trò chuyện không đổi.
    await page.getByText('Tí Bot trả lời: Tên cũ').waitFor()
  })

  check('E2E-SM-04f', 'Gia sư: đổi tên bị lỗi máy chủ → báo lỗi, giữ ô nhập; thử lại thì lưu được', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    const chatSession = seedChat(api, id, { title: 'Tên cũ' })
    await go(page, '/ai-tutor')
    const history = page.getByRole('complementary', { name: 'Các cuộc trò chuyện' })
    api.student.fail.set(`PATCH /learning-sessions/${chatSession.id}/title`, 500)
    await history.getByRole('button', { name: 'Đổi tên' }).click()
    await history.getByLabel('Tên mới của cuộc trò chuyện').fill('Tên mới')
    await history.getByRole('button', { name: 'Lưu' }).click()
    await history.getByRole('alert').waitFor()
    assert.equal(await history.getByLabel('Tên mới của cuộc trò chuyện').inputValue(), 'Tên mới')
    api.student.fail.clear()
    await history.getByRole('button', { name: 'Lưu' }).click()
    await history.getByRole('button', { name: /Tên mới/ }).waitFor()
    assert.equal(await history.getByRole('alert').count(), 0)
  })

  /* ---------- Ôn luyện ---------- */
  check('E2E-SM-05', 'Ôn luyện chưa có gì → lời nhắc + "Chọn bài để học" về đúng lớp', async ({ page, context }) => {
    await student(context, page)
    await go(page, '/review')
    await page.getByRole('heading', { name: 'Em chưa luyện tập bài nào' }).waitFor()
    await page.getByRole('link', { name: 'Chọn bài để học' }).click()
    await expectPath(page, '/lessons/3')
  })

  check('E2E-SM-06', 'Ôn luyện: còn câu vở bài tập sai → thẻ bài cần luyện, mở thẳng vở bài tập', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    seedWorkbook(api, id, { wrong: ['wb-q1'] })
    await go(page, '/review')
    const section = page.getByRole('region', { name: /Bài học cần luyện tập \(1\)/ })
    const item = section.locator('article').filter({ hasText: 'Các thành phần của máy tính' })
    await item.getByText('Còn 1 câu vở bài tập làm sai').waitFor()
    await item.getByText('4/5 câu').waitFor()
    await item.getByRole('link', { name: '📒 Vở bài tập' }).click()
    await expectPath(page, '/learn/lesson-a1-1/workbook')
  })

  check('E2E-SM-07', 'Ôn luyện: luyện tập bỏ dở → "Chưa làm xong", nút "Luyện lại" mở trang luyện tập', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    seedPractice(api, id, { done: 1 })
    await go(page, '/review')
    const item = page.locator('article').filter({ hasText: 'Các thành phần của máy tính' })
    await item.getByText('Chưa làm xong bài luyện tập').waitFor()
    await item.getByRole('link', { name: 'Luyện lại →' }).click()
    await expectPath(page, '/learn/lesson-a1-1/practice')
  })

  check('E2E-SM-08', 'Ôn luyện: phải xem đáp án → nêu lý do; bài làm tốt → vào "Bài em đã vững"', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    seedPractice(api, id, { revealed: 1 })
    seedPractice(api, id, { lessonId: 'lesson-f1-1', title: 'Luyện tập: Em làm quen với phần mềm' })
    await go(page, '/review')
    await page.locator('article').filter({ hasText: 'Các thành phần của máy tính' }).getByText('Phải xem đáp án 1 câu').waitFor()
    await page.getByRole('region', { name: /Bài em đã vững \(1\)/ }).getByText(/Em làm quen với phần mềm/).waitFor()
  })

  check('E2E-SM-09', 'Ôn luyện: tất cả bài làm tốt → lời khen, không có bài cần luyện', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    seedPractice(api, id)
    seedWorkbook(api, id)
    await go(page, '/review')
    await page.getByText(/Tuyệt vời! Em làm tốt tất cả các bài đã luyện/).waitFor()
    await page.getByRole('region', { name: /Bài em đã vững \(1\)/ }).waitFor()
  })

  check('E2E-SM-10', 'Ôn luyện: kiến thức còn yếu (đúng lớp) → mức nắm vững + link luyện câu gợi ý; lớp khác bị ẩn', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    api.student.weakPoints.set(id, [
      { knowledge_unit_id: 'ku-1', code: 'KU3-01', title: 'Thiết bị vào ra', grade_level: 3, status: 'review', mastery_score: 0.25, attempts_count: 4, correct_count: 1,
        review_question: { question_id: 'wb-q1', grade_level: 3, series_code: 'CD', lesson_code: 'A1-B1' } },
      { knowledge_unit_id: 'ku-9', code: 'KU4-01', title: 'Kiến thức lớp 4', grade_level: 4, status: 'learning', mastery_score: 0.5, attempts_count: 2, correct_count: 1, review_question: null },
    ])
    await go(page, '/review')
    const section = page.getByRole('region', { name: /Kiến thức em còn yếu \(1\)/ })
    const item = section.locator('li').filter({ hasText: 'Thiết bị vào ra' })
    await item.getByText('Cần ôn lại').waitFor()
    await item.getByText('1/4 lần đúng').waitFor()
    assert.equal(await item.getByRole('progressbar').getAttribute('aria-valuenow'), '25')
    assert.equal(await page.getByText('Kiến thức lớp 4').count(), 0)
    await item.getByRole('link', { name: 'Luyện câu gợi ý →' }).click()
    await expectPath(page, '/learn/lesson-a1-1/workbook')
  })

  check('E2E-SM-11', 'Ôn luyện: tải tiến độ lỗi → vẫn mở trang, báo "Một phần kết quả… chưa tải được"', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    seedChat(api, id, { title: 'Có học' })
    api.student.fail.set('GET /workbook/progress', 500)
    await go(page, '/review')
    await page.getByRole('status').filter({ hasText: 'Một phần kết quả học tập chưa tải được' }).waitFor()
  })

  check('E2E-SM-12', 'Ôn luyện: tải lịch sử học lỗi → báo lỗi, Thử lại thành công', async ({ page, context }) => {
    const { api } = await student(context, page)
    api.student.fail.set('GET /learning-sessions', 500)
    await go(page, '/review')
    const alert = page.getByRole('alert').filter({ hasText: 'Máy chủ gặp sự cố' })
    await alert.waitFor()
    api.student.fail.clear()
    await alert.getByRole('button', { name: 'Thử lại' }).click()
    await page.getByRole('heading', { name: 'Em chưa luyện tập bài nào' }).waitFor()
  })

  /* ---------- Tiến độ ---------- */
  check('E2E-SM-13', 'Tiến độ: số liệu tổng hợp đúng từ luyện tập + vở bài tập', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    seedPractice(api, id)
    seedWorkbook(api, id, { wrong: ['wb-q2'] })
    await go(page, '/progress')
    const tiles = page.getByRole('region', { name: 'Thống kê tổng quan' })
    await tiles.waitFor()
    // Câu đã luyện = 3 câu luyện tập + 6 câu vở bài tập; câu đúng = (3 + 4) / (3 + 4 + 1) = 88%
    await tiles.getByText('Đã làm · 88% câu đúng').waitFor()
    assert.equal(await stat(page, 'Câu đã luyện'), 'Câu đã luyện: 9 câu. Đã làm · 88% câu đúng')
    assert.equal(await stat(page, 'Bài đã học'), 'Bài đã học: 1 /3 bài. Đã học · 1 bài luyện xong')
    await tiles.getByText('Đã học · 1 bài luyện xong').waitFor()
    for (const [label, value] of [['Luyện tập: làm đúng', '3 câu'], ['Vở bài tập: làm đúng', '4 câu'], ['Vở bài tập: còn sai', '1 câu'], ['Vở bài tập: chờ thầy cô xem', '1 câu']]) {
      await page.locator('li').filter({ hasText: label }).getByText(value, { exact: true }).waitFor()
    }
  })

  check('E2E-SM-14', 'Tiến độ: hoạt động gần đây mở đúng trang (kết quả luyện tập / cuộc trò chuyện)', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    const practice = seedPractice(api, id)
    const chat = seedChat(api, id, { title: 'Bàn phím có mấy hàng phím?', at: new Date(Date.now() - 60000).toISOString() })
    await go(page, '/progress')
    const done = page.getByRole('link', { name: /Luyện tập: Các thành phần của máy tính/ })
    await done.getByText(/3\/3 câu · Hoàn thành/).waitFor()
    await done.click()
    await page.waitForURL((url) => url.pathname === '/learn/lesson-a1-1/practice/result' && url.searchParams.get('session') === practice.id)
    await page.getByText('Tuyệt vời!').waitFor()
    await go(page, '/progress')
    await page.getByRole('link', { name: /Bàn phím có mấy hàng phím\?/ }).click()
    await page.waitForURL((url) => url.pathname === '/ai-tutor' && url.searchParams.get('session_id') === chat.id)
    await page.getByText('Tí Bot trả lời: Bàn phím có mấy hàng phím?').waitFor()
  })

  check('E2E-SM-15', 'Tiến độ: có học hôm nay → chuỗi ngày học = 1', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    seedChat(api, id, { title: 'Hôm nay học' })
    await go(page, '/progress')
    assert.match(await stat(page, 'Chuỗi ngày học'), /^Chuỗi ngày học: 1 ngày\./)
  })

  check('E2E-SM-16', 'Tiến độ: tải lỗi → báo lỗi, Thử lại thành công', async ({ page, context }) => {
    const { api } = await student(context, page)
    api.student.fail.set('GET /learning-sessions', 500)
    await go(page, '/progress')
    const alert = page.getByRole('alert')
    await alert.waitFor()
    api.student.fail.clear()
    await alert.getByRole('button', { name: 'Thử lại' }).click()
    await page.getByRole('region', { name: 'Thống kê tổng quan' }).waitFor()
  })

  check('E2E-SM-16b', 'Tiến độ: mở Gia sư mà chưa hỏi câu nào không tính là phiên học; hỏi 1 câu thì tính', async ({ page, context }) => {
    const { api } = await student(context, page)
    // Mở Gia sư 2 lần (một lần bấm "Cuộc trò chuyện mới") nhưng không hỏi gì → 2 phiên rỗng.
    await go(page, '/ai-tutor')
    await page.getByLabel('Câu hỏi gửi Tí Bot').and(page.locator(':enabled')).waitFor()
    await page.getByRole('button', { name: /Cuộc trò chuyện mới/ }).click()
    await page.waitForURL((url) => !!url.searchParams.get('session_id'))
    await page.getByLabel('Câu hỏi gửi Tí Bot').and(page.locator(':enabled')).waitFor()
    assert.equal(api.calls.filter((c) => c.method === 'POST' && c.path === '/week6/sessions').length, 2)
    await go(page, '/progress')
    await page.getByRole('region', { name: 'Thống kê tổng quan' }).waitFor()
    assert.match(await stat(page, 'Phiên học'), /^Phiên học: 0 phiên\./)
    assert.ok(api.requests.some((r) => r === 'GET /learning-sessions'))
    // Hỏi 1 câu → có 1 phiên học.
    await go(page, '/ai-tutor')
    await page.getByLabel('Câu hỏi gửi Tí Bot').fill('Chuột dùng để làm gì?')
    await page.getByRole('button', { name: 'Gửi', exact: true }).click()
    await page.getByText('Tí Bot trả lời: Chuột dùng để làm gì?').waitFor()
    await go(page, '/progress')
    await page.getByRole('region', { name: 'Thống kê tổng quan' }).waitFor()
    assert.match(await stat(page, 'Phiên học'), /^Phiên học: 1 phiên\./)
  })

  /* ---------- Hồ sơ ---------- */
  check('E2E-SM-17', 'Hồ sơ: hiện tên, vai trò, lớp, email, tên tài khoản, ngày tham gia', async ({ page, context }) => {
    const { user } = await student(context, page)
    await go(page, '/profile')
    await page.getByRole('heading', { name: 'Bé Na' }).waitFor()
    await page.getByText('Học sinh', { exact: true }).waitFor()
    await page.getByText('Lớp 3', { exact: true }).first().waitFor()
    await page.getByText(user.email).first().waitFor()
    assert.equal(await page.getByRole('radio', { name: /Lớp 3/ }).getAttribute('aria-checked'), 'true')
    await page.locator('dd').filter({ hasText: new Intl.DateTimeFormat('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' }).format(new Date()) }).waitFor()
  })

  check('E2E-SM-18', 'Hồ sơ: tên để trống → báo lỗi; Hủy → giữ tên cũ', async ({ page, context }) => {
    await student(context, page)
    await go(page, '/profile')
    await page.getByRole('button', { name: 'Sửa tên' }).click()
    await page.getByLabel('Tên của em').fill('   ')
    await page.getByRole('button', { name: 'Lưu', exact: true }).click()
    await page.getByRole('alert').filter({ hasText: 'Em nhập tên nhé.' }).waitFor()
    await page.getByRole('button', { name: 'Hủy' }).first().click()
    await page.getByRole('heading', { name: 'Bé Na' }).waitFor()
  })

  check('E2E-SM-19', 'Hồ sơ: máy chủ lỗi khi lưu tên → vẫn đổi trên máy này và báo rõ', async ({ page, context }) => {
    await student(context, page)
    await go(page, '/profile')
    await page.route('**/api/v1/profile', (route) => route.request().method() === 'PATCH' ? route.fulfill({ status: 500, contentType: 'application/json', body: '{}' }) : route.fallback())
    await page.getByRole('button', { name: 'Sửa tên' }).click()
    await page.getByLabel('Tên của em').fill('Na Nhí Nhảnh')
    await page.getByRole('button', { name: 'Lưu', exact: true }).click()
    await page.getByRole('status').filter({ hasText: 'Đã lưu tên trên máy này (chưa lưu được lên máy chủ).' }).waitFor()
    await page.getByRole('heading', { name: 'Na Nhí Nhảnh' }).waitFor()
    await page.locator('dd').filter({ hasText: 'Bé Na' }).getByText('(gốc)').waitFor()
  })

  check('E2E-SM-20', 'Hồ sơ: đổi mật khẩu — nhập lại không khớp / trùng mật khẩu cũ → báo lỗi, không gửi', async ({ page, context }) => {
    const { api } = await student(context, page)
    await go(page, '/profile')
    await page.getByRole('button', { name: /Đổi mật khẩu/ }).click()
    const [current, next, confirm] = await page.locator('form input[type=password]').all()
    await current.fill('MatKhau123!')
    await next.fill('MatKhauMoi1')
    await confirm.fill('MatKhauKhac1')
    await page.getByRole('button', { name: 'Lưu mật khẩu' }).click()
    await page.getByRole('alert').filter({ hasText: 'Mật khẩu nhập lại chưa khớp.' }).waitFor()
    await next.fill('MatKhau123!')
    await confirm.fill('MatKhau123!')
    await page.getByRole('button', { name: 'Lưu mật khẩu' }).click()
    await page.getByRole('alert').filter({ hasText: 'Mật khẩu mới phải khác mật khẩu hiện tại.' }).waitFor()
    assert.equal(api.calls.filter((c) => c.path === '/auth/change-password').length, 0)
  })

  check('E2E-SM-21', 'Hồ sơ: thành tích lấy từ bài đã làm (bài đã học, câu đã luyện, chuỗi ngày)', async ({ page, context }) => {
    const { api, id } = await student(context, page)
    seedWorkbook(api, id)
    seedChat(api, id, { title: 'Hôm nay' })
    await go(page, '/profile')
    const box = page.locator('section').filter({ hasText: 'Thành tích của em' })
    const item = (label) => box.locator('article').filter({ hasText: label })
    await item('Câu đã luyện').getByText(/^6/).waitFor()
    await item('Bài đã học').getByText(/^1/).waitFor()
    await item('Chuỗi ngày học').getByText(/^1/).waitFor()
  })

  check('E2E-SM-22', 'Hồ sơ: đổi sang Lớp 4 → Ôn luyện và Tiến độ theo lớp 4', async ({ page, context }) => {
    await student(context, page)
    await go(page, '/profile')
    await page.getByRole('radio', { name: /Lớp 4/ }).click()
    assert.equal(await page.getByRole('radio', { name: /Lớp 4/ }).getAttribute('aria-checked'), 'true')
    await go(page, '/review')
    await page.getByText('Tin học lớp 4').waitFor()
    await page.getByRole('link', { name: 'Chọn bài để học' }).click()
    await expectPath(page, '/lessons/4')
  })
})
