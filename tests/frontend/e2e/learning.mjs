// E2E: duyệt lớp → chủ đề → bài, học bài, luyện tập, tiến độ, ôn luyện, hồ sơ (API giả lập).
import { assert, expectPath, loggedIn, mockApi, addUser, loginUi, origin, suite } from './_lib.mjs'

process.exitCode = await suite('learning', (check) => {
  check('E2E-LN-01', 'Trang lớp 3 hiện chủ đề theo bộ sách, đổi tab bộ sách', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.getByRole('heading', { name: 'Máy tính và em' }).waitFor()
    await page.getByRole('heading', { name: 'Giải quyết vấn đề' }).waitFor()
    const tabs = page.getByRole('tablist', { name: 'Bộ sách' })
    await tabs.getByRole('tab', { name: 'Kết nối tri thức' }).click()
    await page.getByRole('heading', { name: 'Thông tin và xử lý' }).waitFor()
    assert.equal(await page.getByRole('heading', { name: 'Máy tính và em' }).count(), 0)
    assert.match(page.url(), /series=KNTT/)
  })

  check('E2E-LN-02', 'Tìm chủ đề/bài; không có kết quả thì có nút xóa từ khóa', async ({ page, context }) => {
    await loggedIn(context, page)
    const search = page.getByLabel('Tìm chủ đề hoặc bài học')
    await search.fill('phần mềm')
    await page.getByRole('heading', { name: 'Giải quyết vấn đề' }).waitFor()
    assert.equal(await page.getByRole('heading', { name: 'Máy tính và em' }).count(), 0)
    await search.fill('khong-co-gi')
    await page.getByText('Không tìm thấy chủ đề hoặc bài học phù hợp.').waitFor()
    await page.getByRole('button', { name: 'Xóa từ khóa tìm kiếm' }).click()
    await page.getByRole('heading', { name: 'Máy tính và em' }).waitFor()
  })

  check('E2E-LN-03', 'Vào chủ đề → danh sách bài, trạng thái "Chưa học", mở bài', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.getByRole('link', { name: 'Xem các bài học trong chủ đề' }).first().click()
    await expectPath(page, '/lessons/3/A1')
    await page.getByRole('heading', { name: 'Máy tính và em' }).waitFor()
    await page.getByText('Đã học 0/2 bài').waitFor()
    const first = page.getByRole('link', { name: /Bài 1\. Các thành phần của máy tính/ })
    assert.match(await first.innerText(), /Chưa học/)
    await first.click()
    await expectPath(page, '/learn/lesson-a1-1')
  })

  check('E2E-LN-04', 'Trang học bài: hiện tên bài, nội dung, nút "Em sẵn sàng làm bài"', async ({ page, context }) => {
    const { api } = await loggedIn(context, page)
    await page.goto(origin + '/learn/lesson-a1-1')
    await page.getByRole('heading', { name: /Các thành phần của máy tính/ }).first().waitFor()
    await page.getByText('Ghi nhớ').first().waitFor()
    await page.getByRole('button', { name: /Em sẵn sàng làm bài/ }).waitFor()
    assert.ok(api.requests.includes('POST /week6/sessions'), 'Phải tạo phiên học với Tí Bot')
  })

  check('E2E-LN-05', 'Mã bài không tồn tại → "Không tìm thấy bài học"', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.goto(origin + '/learn/khong-co-bai')
    await page.getByRole('heading', { name: 'Không tìm thấy bài học' }).waitFor()
  })

  check('E2E-LN-06', 'Bài chưa có câu luyện tập đã duyệt → khóa nút bắt đầu, gợi ý vở bài tập', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.goto(origin + '/learn/lesson-a1-1/practice')
    await page.getByRole('status').filter({ hasText: 'đang được thầy cô chuẩn bị câu hỏi luyện tập' }).waitFor()
    assert.ok(await page.getByRole('button', { name: 'Bắt đầu luyện tập' }).isDisabled())
    await page.getByRole('link', { name: /vở bài tập/i }).first().waitFor()
  })

  check('E2E-LN-07', 'Backend trả 503 practice_content_not_approved → báo rõ, không chấm giả', async ({ page, context }) => {
    // Bài báo "đã sẵn sàng" nhưng tạo phiên luyện tập bị 503 – đúng tình trạng DB Supabase hiện tại.
    const api = await mockApi(context, { practiceReady: true })
    api.practiceReady = false
    const user = addUser(api, { grade: 3 })
    await loginUi(page, user.email, user.password)
    await expectPath(page, '/lessons/3')
    await page.goto(origin + '/learn/lesson-a1-1/practice')
    await page.getByRole('button', { name: 'Bắt đầu luyện tập' }).click()
    await page.getByRole('alert').filter({ hasText: 'Nội dung luyện tập chưa được backend bật' }).waitFor()
    await expectPath(page, '/learn/lesson-a1-1/practice')
  })

  check('E2E-LN-08', 'Trang tiến độ khi chưa làm bài → trạng thái rỗng thân thiện', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.goto(origin + '/progress')
    await page.getByText('Chưa có câu luyện tập nào').first().waitFor()
  })

  check('E2E-LN-09', 'Trang ôn luyện mở được, không lỗi', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.goto(origin + '/review')
    await page.waitForLoadState('networkidle')
    assert.equal(await page.getByRole('alert').count(), 0, 'Không được có thông báo lỗi')
  })

  check('E2E-LN-10', 'Hồ sơ: đổi lớp → link "Bài học của em" theo lớp mới', async ({ page, context }) => {
    const { api } = await loggedIn(context, page)
    await page.goto(origin + '/profile')
    await page.getByRole('radiogroup', { name: 'Lớp học' }).getByRole('radio', { name: /Lớp 5/ }).click()
    await page.getByRole('link', { name: 'Bài học của em' }).click()
    await expectPath(page, '/lessons/5')
    assert.ok(api.requests.includes('PATCH /profile'))
  })

  check('E2E-LN-11', 'Hồ sơ: đổi tên → tên mới hiện trên thanh tiêu đề', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.goto(origin + '/profile')
    await page.getByRole('button', { name: 'Sửa tên' }).click()
    await page.getByLabel('Tên của em').fill('Na Siêu Nhân')
    await page.getByRole('button', { name: 'Lưu', exact: true }).click()
    await page.getByRole('button', { name: 'Tài khoản Na Siêu Nhân' }).waitFor()
  })
})
