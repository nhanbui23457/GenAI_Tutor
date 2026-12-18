// E2E: khu quản trị (API giả lập, tài khoản admin tạo sẵn trong mock).
import { addUser, assert, confirmAnd, expectPath, lastCall, loggedIn, loginUi, origin, suite } from './_lib.mjs'

const card = (page, name) => page.locator('article').filter({ hasText: name })
async function openStudents(context, page, students) {
  const ctx = await loggedIn(context, page, { role: 'admin' })
  const added = students.map((s) => addUser(ctx.api, s))
  await page.goto(origin + '/admin/students', { waitUntil: 'domcontentloaded' })
  return { ...ctx, added }
}
async function openDetail(page, name) {
  await card(page, name).getByRole('button', { name: 'Xem chi tiết' }).click()
  return page.getByRole('dialog', { name })
}

process.exitCode = await suite('admin', (check) => {
  check('E2E-AD-01', 'Admin đăng nhập → vào thẳng /admin, không hỏi chọn lớp', async ({ page, context }) => {
    await loggedIn(context, page, { role: 'admin' })
    await expectPath(page, '/admin')
    await page.getByRole('heading', { name: 'Xin chào, Cô Quản Trị! 👋' }).waitFor()
    assert.equal(await page.getByRole('dialog').count(), 0)
  })

  check('E2E-AD-02', 'Tổng quan hiện số liệu theo lớp, không báo lỗi', async ({ page, context }) => {
    const { api } = await loggedIn(context, page, { role: 'admin' })
    addUser(api, { name: 'Học sinh A', grade: 3 })
    await page.reload()
    await page.getByRole('region', { name: 'Số liệu tổng' }).waitFor()
    await page.waitForLoadState('networkidle')
    assert.equal(await page.getByRole('alert').count(), 0)
    for (const path of ['GET /admin/topics', 'GET /admin/lessons', 'GET /admin/students']) assert.ok(api.requests.includes(path), `Thiếu ${path}`)
  })

  check('E2E-AD-02b', 'Tổng quan: học sinh chưa chọn lớp có dòng riêng, "Tổng cộng" khớp ô số học sinh', async ({ page, context }) => {
    const { api } = await loggedIn(context, page, { role: 'admin' })
    addUser(api, { name: 'Học sinh lớp 3', grade: 3 })
    addUser(api, { name: 'Học sinh lớp 5', grade: 5 })
    addUser(api, { name: 'Học sinh mới', grade: null })
    await page.reload()
    const metrics = page.getByRole('region', { name: 'Số liệu tổng' })
    await metrics.getByText('học sinh', { exact: true }).waitFor()
    await page.waitForLoadState('networkidle')
    const row = page.getByRole('row', { name: /Chưa chọn lớp/ })
    await row.waitFor()
    assert.match((await row.innerText()).replace(/\s+/g, ' '), /Chưa chọn lớp — — 1$/)
    const studentsMetric = (await metrics.innerText()).match(/(\d+)\s*học sinh/)?.[1]
    const totalCells = await page.getByRole('row', { name: /Tổng cộng/ }).getByRole('cell').allInnerTexts()
    assert.equal(studentsMetric, '3')
    assert.equal(totalCells.at(-1), '3')
  })

  check('E2E-AD-02c', 'Tổng quan: mọi học sinh đã chọn lớp → không có dòng "Chưa chọn lớp"', async ({ page, context }) => {
    const { api } = await loggedIn(context, page, { role: 'admin' })
    addUser(api, { name: 'Học sinh lớp 4', grade: 4 })
    await page.reload()
    await page.getByRole('row', { name: /Tổng cộng/ }).waitFor()
    await page.waitForLoadState('networkidle')
    assert.equal(await page.getByRole('row', { name: /Chưa chọn lớp/ }).count(), 0)
    assert.equal((await page.getByRole('row', { name: /Tổng cộng/ }).getByRole('cell').allInnerTexts()).at(-1), '1')
  })

  check('E2E-AD-03', 'Quản lý học sinh: hiện danh sách, tìm theo tên', async ({ page, context }) => {
    const { api } = await loggedIn(context, page, { role: 'admin' })
    addUser(api, { name: 'Trần Minh Khang', grade: 3 })
    addUser(api, { name: 'Lê Thu Hà', grade: 4 })
    await page.goto(origin + '/admin/students')
    await page.getByRole('heading', { name: 'Quản lý học sinh' }).waitFor()
    await page.getByText('Trần Minh Khang').first().waitFor()
    await page.getByLabel('Tìm học sinh').fill('Thu Hà')
    await page.getByText('Lê Thu Hà').first().waitFor()
    assert.equal(await page.getByText('Trần Minh Khang').count(), 0)
  })

  check('E2E-AD-04', 'Quản lý chủ đề: chọn lớp 3 → danh sách chủ đề, tìm chủ đề', async ({ page, context }) => {
    await loggedIn(context, page, { role: 'admin' })
    await page.goto(origin + '/admin/lessons')
    await page.getByRole('heading', { name: 'Quản lý chủ đề' }).waitFor()
    await page.getByRole('button', { name: /Xem chủ đề/ }).first().click()
    const search = page.getByLabel('Tìm chủ đề')
    await search.waitFor()
    await page.getByText('Máy tính và em').first().waitFor()
    await search.fill('Giải quyết')
    await page.getByText('Giải quyết vấn đề').first().waitFor()
    assert.equal(await page.getByText('Máy tính và em').count(), 0)
  })

  check('E2E-AD-05', 'Quản lý câu hỏi mở được, không lỗi JavaScript', async ({ page, context }) => {
    await loggedIn(context, page, { role: 'admin' })
    await page.goto(origin + '/admin/questions', { waitUntil: 'domcontentloaded' })
    await page.getByRole('heading', { name: 'Quản lý câu hỏi' }).waitFor()
    await expectPath(page, '/admin/questions')
  })

  check('E2E-AD-07', 'Admin đăng xuất → về /login (BUG-01)', async ({ page, context }) => {
    await loggedIn(context, page, { role: 'admin' })
    await page.getByRole('button', { name: 'Đăng xuất' }).first().click()
    await expectPath(page, '/login')
  })

  check('E2E-AD-06', 'Admin bị hạ quyền (máy chủ trả 403) → bị chặn dù token cũ ghi admin', async ({ page, context }) => {
    await loggedIn(context, page, { role: 'admin' })
    await page.route('**/api/v1/auth/admin', (route) => route.fulfill({ status: 403, contentType: 'application/json', body: '{"detail":"Forbidden"}' }))
    await page.goto(origin + '/admin/students')
    await page.getByRole('alert').filter({ hasText: 'Bạn không có quyền truy cập khu vực quản trị.' }).waitFor()
  })

  check('E2E-AD-08', 'Menu quản trị chuyển được giữa Tổng quan / Chủ đề / Câu hỏi / Học sinh', async ({ page, context }) => {
    await loggedIn(context, page, { role: 'admin' })
    for (const [label, path, heading] of [['Chủ đề', '/admin/lessons', 'Quản lý chủ đề'], ['Câu hỏi', '/admin/questions', 'Quản lý câu hỏi'], ['Học sinh', '/admin/students', 'Quản lý học sinh'], ['Tổng quan', '/admin', 'Xin chào, Cô Quản Trị! 👋']]) {
      await page.getByRole('link', { name: label }).first().click()
      await expectPath(page, path)
      await page.getByRole('heading', { name: heading }).waitFor()
    }
  })

  check('E2E-AD-09', 'Học sinh: lọc theo lớp, chưa chọn lớp, trạng thái; Xóa bộ lọc; sắp xếp', async ({ page, context }) => {
    const { api } = await openStudents(context, page, [{ name: 'An Lớp Ba', grade: 3 }, { name: 'Bình Lớp Bốn', grade: 4 }, { name: 'Chi Chưa Chọn' }])
    const [, bình] = [...api.users.values()].filter((u) => u.student.role === 'student')
    bình.active = false
    bình.started = 5
    await page.reload({ waitUntil: 'domcontentloaded' })
    await card(page, 'An Lớp Ba').waitFor()
    await page.getByText('Hiển thị 3 / 3 học sinh').waitFor()
    await page.getByRole('button', { name: 'Lớp 4', exact: true }).click()
    await page.getByText('Hiển thị 1 / 3 học sinh').waitFor()
    await card(page, 'Bình Lớp Bốn').waitFor()
    await page.getByRole('button', { name: 'Chưa chọn lớp', exact: true }).click()
    await card(page, 'Chi Chưa Chọn').waitFor()
    assert.equal(await card(page, 'Bình Lớp Bốn').count(), 0)
    await page.getByRole('button', { name: 'Tất cả lớp' }).click()
    await page.getByRole('button', { name: 'Đã khóa', exact: true }).click()
    await page.getByText('Hiển thị 1 / 3 học sinh').waitFor()
    await page.getByRole('button', { name: 'Xóa bộ lọc' }).click()
    await page.getByText('Hiển thị 3 / 3 học sinh').waitFor()
    await page.getByLabel('Sắp xếp').selectOption('progress')
    assert.equal(await page.locator('article h3').first().textContent(), 'Bình Lớp Bốn')
  })

  check('E2E-AD-10', 'Học sinh chưa học bài nào hiện ở mục "Chưa bắt đầu học", bấm mở chi tiết', async ({ page, context }) => {
    const { api } = await openStudents(context, page, [{ name: 'Dũng Mới Vào', grade: 3 }])
    ;[...api.users.values()].find((u) => u.student.name === 'Dũng Mới Vào').started = 0
    await page.reload({ waitUntil: 'domcontentloaded' })
    const section = page.locator('section').filter({ has: page.getByRole('heading', { name: /Chưa bắt đầu học \(1\)/ }) })
    await section.getByRole('button', { name: /Dũng Mới Vào/ }).click()
    await page.getByRole('dialog', { name: 'Dũng Mới Vào' }).waitFor()
  })

  check('E2E-AD-11', 'Chi tiết học sinh không còn ô "Ghi chú của giáo viên"', async ({ page, context }) => {
    await openStudents(context, page, [{ name: 'Em Không Ghi Chú', grade: 3 }])
    const dialog = await openDetail(page, 'Em Không Ghi Chú')
    await dialog.getByText('Đặt lại mật khẩu (khi học sinh quên)').waitFor()
    assert.equal(await dialog.getByText(/Ghi chú của giáo viên/).count(), 0)
    assert.equal(await dialog.getByRole('button', { name: 'Lưu ghi chú' }).count(), 0)
    assert.equal(await card(page, 'Em Không Ghi Chú').getByText('📝').count(), 0)
  })

  check('E2E-AD-12', 'Khóa tài khoản: Hủy → không khóa; đồng ý → học sinh không đăng nhập được; mở khóa → đăng nhập lại được', async ({ page, context }) => {
    const { api, added } = await openStudents(context, page, [{ name: 'Em Bị Khóa', grade: 3 }])
    const dialog = await openDetail(page, 'Em Bị Khóa')
    await confirmAnd(page, false, () => dialog.getByRole('button', { name: '🔒 Khóa tài khoản' }).click())
    assert.equal(lastCall(api, 'PATCH', `/admin/students/${added[0].student.id}`), undefined)
    const message = await confirmAnd(page, true, () => dialog.getByRole('button', { name: '🔒 Khóa tài khoản' }).click())
    assert.match(message, /Khóa tài khoản của Em Bị Khóa\?/)
    await dialog.getByRole('status').filter({ hasText: 'Đã khóa tài khoản.' }).waitFor()
    await dialog.getByText('Đã khóa', { exact: true }).waitFor()
    await dialog.getByRole('button', { name: 'Đóng' }).click()
    await card(page, 'Em Bị Khóa').getByTitle('Tài khoản đã khóa').waitFor()

    await page.getByRole('button', { name: 'Đăng xuất' }).first().click()
    await expectPath(page, '/login')
    await loginUi(page, added[0].email, added[0].password)
    await page.getByRole('alert').filter({ hasText: 'Email hoặc mật khẩu không đúng.' }).waitFor()

    ;[...api.users.values()].find((u) => u.student.id === added[0].student.id).active = true
    await loginUi(page, added[0].email, added[0].password)
    await page.waitForURL((url) => url.pathname !== '/login')
  })

  check('E2E-AD-13', 'Đặt lại mật khẩu: dưới 8 ký tự bị chặn; đặt mới → mật khẩu cũ hỏng, mật khẩu mới dùng được', async ({ page, context }) => {
    const { api, added } = await openStudents(context, page, [{ name: 'Em Quên Mật Khẩu', grade: 3 }])
    const dialog = await openDetail(page, 'Em Quên Mật Khẩu')
    const input = dialog.getByPlaceholder('Mật khẩu mới, ít nhất 8 ký tự')
    await input.fill('abc')
    await dialog.getByRole('button', { name: 'Đặt mật khẩu' }).click()
    assert.equal(await input.evaluate((el) => el.validity.tooShort), true)
    assert.equal(lastCall(api, 'POST', /reset-password$/), undefined)
    await input.fill('MatKhauMoi9')
    await dialog.getByRole('button', { name: 'Đặt mật khẩu' }).click()
    await dialog.getByRole('status').filter({ hasText: 'Đã đặt mật khẩu mới.' }).waitFor()
    assert.equal(await input.inputValue(), '')

    await page.getByRole('button', { name: 'Đóng' }).click()
    await page.getByRole('button', { name: 'Đăng xuất' }).first().click()
    await expectPath(page, '/login')
    await loginUi(page, added[0].email, added[0].password)
    await page.getByRole('alert').filter({ hasText: 'Email hoặc mật khẩu không đúng.' }).waitFor()
    await loginUi(page, added[0].email, 'MatKhauMoi9')
    await page.waitForURL((url) => url.pathname !== '/login')
  })

  check('E2E-AD-14', 'Danh sách học sinh lỗi 500 → báo lỗi + Thử lại thành công', async ({ page, context }) => {
    const { api } = await loggedIn(context, page, { role: 'admin' })
    addUser(api, { name: 'Em Sau Lỗi', grade: 3 })
    api.admin.fail.set('GET /admin/students', 500)
    await page.goto(origin + '/admin/students', { waitUntil: 'domcontentloaded' })
    const alert = page.getByRole('alert').filter({ hasText: 'Máy chủ gặp sự cố' })
    await alert.waitFor()
    api.admin.fail.clear()
    await alert.getByRole('button', { name: 'Thử lại' }).click()
    await card(page, 'Em Sau Lỗi').waitFor()
  })

  check('E2E-AD-15', 'Khóa tài khoản lỗi máy chủ → báo lỗi trong hộp chi tiết, trạng thái không đổi', async ({ page, context }) => {
    const { api, added } = await openStudents(context, page, [{ name: 'Em Lỗi Khóa', grade: 3 }])
    api.admin.fail.set(`PATCH /admin/students/${added[0].student.id}`, 500)
    const dialog = await openDetail(page, 'Em Lỗi Khóa')
    await confirmAnd(page, true, () => dialog.getByRole('button', { name: '🔒 Khóa tài khoản' }).click())
    await dialog.getByRole('alert').filter({ hasText: 'Máy chủ gặp sự cố' }).waitFor()
    await dialog.getByRole('button', { name: '🔒 Khóa tài khoản' }).waitFor()
  })
})
