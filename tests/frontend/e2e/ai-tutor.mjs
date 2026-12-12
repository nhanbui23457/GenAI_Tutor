// E2E: Gia sư AI (/ai-tutor) – gửi câu hỏi, nhận trả lời, lịch sử trò chuyện (API giả lập).
import { assert, loggedIn, origin, suite } from './_lib.mjs'

const chat = (page) => page.getByLabel('Cuộc trò chuyện với Tí Bot')
const input = (page) => page.getByLabel('Câu hỏi gửi Tí Bot')

async function ask(page, text) {
  await input(page).fill(text)
  await page.getByRole('button', { name: 'Gửi', exact: true }).click()
  await chat(page).getByText(`Tí Bot trả lời: ${text}`).waitFor()
}

process.exitCode = await suite('ai-tutor', (check) => {
  check('E2E-AI-01', 'Mở trang → lời chào theo tên, có câu gợi ý', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.goto(origin + '/ai-tutor')
    await chat(page).getByText('Chào Na! Tí Bot là gia sư Tin học của em.').waitFor()
    await page.getByRole('button', { name: /Internet là gì\?/ }).waitFor()
    await page.getByText('Chưa có cuộc trò chuyện nào.').waitFor()
  })

  check('E2E-AI-02', 'Gửi câu hỏi → hiện câu hỏi và câu trả lời; gửi kèm lớp đã chọn', async ({ page, context }) => {
    const { api } = await loggedIn(context, page)
    await page.goto(origin + '/ai-tutor')
    await ask(page, 'Chuột máy tính dùng để làm gì?')
    await chat(page).getByText('Chuột máy tính dùng để làm gì?', { exact: true }).waitFor()
    const session = [...api.sessions.values()].find((item) => item.mode === 'free_chat' && item.messages.length)
    assert.equal(session.grade, 3, 'Lần hỏi đầu phải đặt ngữ cảnh lớp 3')
  })

  check('E2E-AI-03', 'Bấm câu gợi ý → gửi đúng câu đó', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.goto(origin + '/ai-tutor')
    // Bấm ngay khi nút bật, không đợi phiên ổn định (kiểm tra BUG-02 không quay lại).
    await page.getByRole('button', { name: /Internet là gì\?/ }).click()
    await chat(page).getByText('Tí Bot trả lời: Internet là gì?').waitFor()
  })

  check('E2E-AI-04', 'Cuộc trò chuyện vào lịch sử, tên theo câu hỏi đầu; F5 vẫn còn tin nhắn', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.goto(origin + '/ai-tutor')
    await ask(page, 'Bàn phím có bao nhiêu phím?')
    const history = page.getByRole('complementary', { name: 'Các cuộc trò chuyện' })
    await history.getByText('Bàn phím có bao nhiêu phím?').waitFor()
    assert.match(page.url(), /session_id=/)
    await page.reload()
    await chat(page).getByText('Tí Bot trả lời: Bàn phím có bao nhiêu phím?').waitFor()
  })

  check('E2E-AI-05', '"Cuộc trò chuyện mới" → khung trống, mở lại được cuộc cũ', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.goto(origin + '/ai-tutor')
    await ask(page, 'Màn hình là gì?')
    await page.getByRole('button', { name: /Cuộc trò chuyện mới/ }).click()
    await chat(page).getByText('Chào Na!', { exact: false }).waitFor()
    assert.equal(await chat(page).getByText('Tí Bot trả lời: Màn hình là gì?').count(), 0)
    await page.getByRole('complementary', { name: 'Các cuộc trò chuyện' }).getByRole('button', { name: /Màn hình là gì\?/ }).click()
    await chat(page).getByText('Tí Bot trả lời: Màn hình là gì?').waitFor()
  })

  check('E2E-AI-06', 'Máy chủ lỗi 500 khi gửi → báo lỗi, có nút Thử lại', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.route('**/api/v1/week6/sessions/*/events', (route) => route.fulfill({ status: 500, contentType: 'application/json', body: '{}' }))
    await page.goto(origin + '/ai-tutor')
    await input(page).fill('Câu này sẽ lỗi')
    await page.getByRole('button', { name: 'Gửi', exact: true }).click()
    const alert = page.getByRole('alert').filter({ hasText: 'Dịch vụ tạm thời không khả dụng' })
    await alert.waitFor()
    await alert.getByRole('button', { name: 'Thử lại' }).waitFor()
  })

  check('E2E-AI-07', 'Ô nhập rỗng → không gửi', async ({ page, context }) => {
    const { api } = await loggedIn(context, page)
    await page.goto(origin + '/ai-tutor')
    await input(page).waitFor()
    const before = api.requests.filter((item) => item.endsWith('/events')).length
    const send = page.getByRole('button', { name: 'Gửi', exact: true })
    if (await send.isEnabled()) await send.click()
    await page.waitForTimeout(300)
    assert.equal(api.requests.filter((item) => item.endsWith('/events')).length, before)
  })
})
