// E2E quản trị: chủ đề và bài học (/admin/lessons). API giả lập có trạng thái (_admin-mock.mjs).
import { PNG } from './_admin-mock.mjs'
import { assert, confirmAnd, lastCall, loggedIn, origin, suite } from './_lib.mjs'

async function openGrade(context, page, query = 'grade=3') {
  const ctx = await loggedIn(context, page, { role: 'admin' })
  await page.goto(`${origin}/admin/lessons?${query}`, { waitUntil: 'domcontentloaded' })
  return ctx
}
const topicCard = (page, title) => page.locator('article').filter({ has: page.getByRole('heading', { name: title }) })
const lessonRow = (page, title) => page.locator('li').filter({ hasText: title })
const studentCatalog = (page) => page.evaluate(async () => (await (await fetch('/api/v1/lessons?grade_level=3')).json()).map((l) => l.title))

process.exitCode = await suite('admin-content', (check) => {
  /* ---------- Chủ đề ---------- */
  check('E2E-AC-01', 'Danh sách lớp → chọn Lớp 3 → thấy chủ đề cả 2 bộ sách', async ({ page, context }) => {
    await openGrade(context, page, '')
    await page.getByRole('button', { name: /Xem chủ đề/ }).first().click()
    await page.getByRole('heading', { name: 'Chủ đề Lớp 3' }).waitFor()
    await page.getByText('3 chủ đề · 4 bài học').waitFor()
    for (const title of ['Máy tính và em', 'Giải quyết vấn đề', 'Thông tin và xử lý']) await topicCard(page, title).waitFor()
  })

  check('E2E-AC-02', 'Lọc chủ đề theo bộ sách', async ({ page, context }) => {
    await openGrade(context, page)
    await page.getByRole('button', { name: 'Kết nối tri thức' }).click()
    await topicCard(page, 'Thông tin và xử lý').waitFor()
    assert.equal(await topicCard(page, 'Máy tính và em').count(), 0)
    await page.getByRole('button', { name: 'Tất cả bộ sách' }).click()
    await topicCard(page, 'Máy tính và em').waitFor()
  })

  check('E2E-AC-03', 'Thêm chủ đề mới (bộ Kết nối tri thức) → hiện ngay trong danh sách', async ({ page, context }) => {
    const { api } = await openGrade(context, page)
    await page.getByRole('button', { name: '+ Thêm chủ đề' }).click()
    const dialog = page.getByRole('dialog', { name: 'Thêm chủ đề' })
    await dialog.getByLabel('Tên chủ đề').fill('Đạo đức số')
    // Mã và thứ tự tự điền theo bộ sách đang chọn (Cánh Diều có A1, F1 → G; đứng thứ 3).
    assert.equal(await dialog.getByLabel('Mã chủ đề').inputValue(), 'G')
    assert.equal(await dialog.getByLabel('Thứ tự hiển thị').inputValue(), '3')
    await dialog.getByLabel('Mã chủ đề').fill('K9')
    await dialog.getByLabel('Bộ sách').selectOption({ label: 'Kết nối tri thức' })
    await dialog.getByLabel('Thứ tự hiển thị').fill('5')
    await dialog.getByRole('button', { name: 'Lưu chủ đề' }).click()
    await dialog.waitFor({ state: 'detached' })
    await topicCard(page, 'Đạo đức số').getByText('Kết nối tri thức').waitFor()
    assert.deepEqual(lastCall(api, 'POST', '/admin/topics').body, { textbook_edition_id: 'ed-kn-3', code: 'K9', title: 'Đạo đức số', sort_order: 5 })
  })

  check('E2E-AC-04', 'Thêm chủ đề: mã sai định dạng → báo lỗi, không gửi request', async ({ page, context }) => {
    const { api } = await openGrade(context, page)
    await page.getByRole('button', { name: '+ Thêm chủ đề' }).click()
    const dialog = page.getByRole('dialog', { name: 'Thêm chủ đề' })
    await dialog.getByLabel('Tên chủ đề').fill('Chủ đề lỗi')
    await dialog.getByLabel('Mã chủ đề').fill('A 3!')
    await dialog.getByRole('button', { name: 'Lưu chủ đề' }).click()
    await dialog.getByRole('alert').filter({ hasText: 'Mã chủ đề chỉ gồm chữ không dấu' }).waitFor()
    assert.equal(lastCall(api, 'POST', '/admin/topics'), undefined)
  })

  check('E2E-AC-05', 'Thêm chủ đề: mã đã tồn tại → báo ngay khi gõ, bấm Lưu không gửi request, form vẫn mở', async ({ page, context }) => {
    const { api } = await openGrade(context, page)
    await page.getByRole('button', { name: '+ Thêm chủ đề' }).click()
    const dialog = page.getByRole('dialog', { name: 'Thêm chủ đề' })
    await dialog.getByLabel('Tên chủ đề').fill('Trùng mã')
    await dialog.getByLabel('Mã chủ đề').fill('a1')
    await dialog.getByText('Mã này đã dùng cho chủ đề "Máy tính và em".').waitFor()
    await dialog.getByText('Mã đã có: A1, F1').waitFor()
    await dialog.getByRole('button', { name: 'Lưu chủ đề' }).click()
    await dialog.getByRole('alert').filter({ hasText: 'Mã chủ đề "A1" đã dùng cho chủ đề "Máy tính và em"' }).waitFor()
    assert.equal(lastCall(api, 'POST', '/admin/topics'), undefined)
    await dialog.getByRole('button', { name: 'Dùng mã tự động' }).click()
    assert.equal(await dialog.getByLabel('Mã chủ đề').inputValue(), 'G')
    await dialog.getByRole('button', { name: 'Hủy' }).click()
    await dialog.waitFor({ state: 'detached' })
  })

  check('E2E-AC-06', 'Sửa chủ đề: đổi tên, không cho sửa mã / bộ sách', async ({ page, context }) => {
    const { api } = await openGrade(context, page)
    await topicCard(page, 'Giải quyết vấn đề').getByRole('button', { name: 'Sửa' }).click()
    const dialog = page.getByRole('dialog', { name: 'Sửa chủ đề' })
    assert.equal(await dialog.getByLabel('Mã chủ đề').count(), 0)
    await dialog.getByLabel('Tên chủ đề').fill('Giải quyết vấn đề với máy tính')
    await dialog.getByRole('button', { name: 'Lưu chủ đề' }).click()
    await topicCard(page, 'Giải quyết vấn đề với máy tính').waitFor()
    // Chỉ đổi tên: không gửi thứ tự, để chủ đề không bị xê dịch.
    assert.deepEqual(lastCall(api, 'PATCH', '/admin/topics/t2').body, { title: 'Giải quyết vấn đề với máy tính' })
  })

  check('E2E-AC-07', 'Ẩn chủ đề: bấm Hủy ở hộp xác nhận → không đổi gì', async ({ page, context }) => {
    const { api } = await openGrade(context, page)
    const message = await confirmAnd(page, false, () => topicCard(page, 'Máy tính và em').getByRole('button', { name: 'Ẩn' }).click())
    assert.match(message, /Ẩn chủ đề "Máy tính và em"/)
    assert.equal(lastCall(api, 'DELETE', '/admin/topics/t1'), undefined)
    await topicCard(page, 'Máy tính và em').getByRole('button', { name: 'Ẩn' }).waitFor()
  })

  check('E2E-AC-08', 'Ẩn chủ đề → học sinh không thấy bài của chủ đề; khôi phục → thấy lại', async ({ page, context }) => {
    await openGrade(context, page)
    await confirmAnd(page, true, () => topicCard(page, 'Máy tính và em').getByRole('button', { name: 'Ẩn' }).click())
    await topicCard(page, 'Máy tính và em').waitFor({ state: 'detached' })
    assert.ok(!(await studentCatalog(page)).includes('Các thành phần của máy tính'))
    await page.getByLabel('Hiện cả mục đã ẩn').check()
    const card = topicCard(page, /Máy tính và em/)
    await card.getByText('Đã ẩn').waitFor()
    await card.getByRole('button', { name: 'Khôi phục' }).click()
    await card.getByRole('button', { name: 'Ẩn' }).waitFor()
    assert.ok((await studentCatalog(page)).includes('Các thành phần của máy tính'))
  })

  check('E2E-AC-09', 'Tải chủ đề lỗi 500 → báo lỗi + Thử lại thành công', async ({ page, context }) => {
    const { api } = await loggedIn(context, page, { role: 'admin' })
    api.admin.fail.set('GET /admin/topics', 500)
    await page.goto(`${origin}/admin/lessons?grade=3`, { waitUntil: 'domcontentloaded' })
    const alert = page.getByRole('alert').filter({ hasText: 'Máy chủ gặp sự cố' })
    await alert.waitFor()
    api.admin.fail.clear()
    await alert.getByRole('button', { name: 'Thử lại' }).click()
    await topicCard(page, 'Máy tính và em').waitFor()
  })

  /* ---------- Bài học ---------- */
  check('E2E-AC-10', 'Mở chủ đề → danh sách bài, tìm bài, quay lại danh sách chủ đề', async ({ page, context }) => {
    await openGrade(context, page)
    await topicCard(page, 'Máy tính và em').getByRole('button', { name: 'Xem bài học →' }).click()
    await page.getByRole('heading', { name: 'Máy tính và em' }).waitFor()
    await lessonRow(page, 'Làm việc với máy tính').waitFor()
    await page.getByLabel('Tìm bài học').fill('thành phần')
    await lessonRow(page, 'Các thành phần của máy tính').waitFor()
    assert.equal(await lessonRow(page, 'Làm việc với máy tính').count(), 0)
    await page.getByRole('button', { name: '← Danh sách chủ đề' }).click()
    await page.getByRole('heading', { name: 'Chủ đề Lớp 3' }).waitFor()
  })

  check('E2E-AC-11', 'Thêm bài học có nội dung Markdown → hiện trong danh sách và trong mục học của học sinh', async ({ page, context }) => {
    const { api } = await openGrade(context, page, 'grade=3&topic=t1')
    await page.getByRole('button', { name: '+ Thêm bài học' }).click()
    const dialog = page.getByRole('dialog', { name: 'Thêm bài học' })
    // Mã bài tự đặt tiếp theo bài cuối của chủ đề (A1-B1, A1-B2 → A1-B3), thứ tự xếp cuối.
    assert.equal(await dialog.getByLabel('Mã bài').inputValue(), 'A1-B3')
    assert.equal(await dialog.getByLabel('Thứ tự trong chủ đề').inputValue(), '3')
    await dialog.getByLabel('Mã bài').fill('A1-B9')
    await dialog.getByLabel('Tên bài học').fill('Bài 9. Giữ gìn máy tính')
    await dialog.getByLabel('Nội dung bài (Markdown)').fill('## Ghi nhớ\nLau bụi màn hình **nhẹ nhàng**.')
    await dialog.getByRole('button', { name: 'Lưu bài học' }).click()
    await dialog.waitFor({ state: 'detached' })
    await lessonRow(page, 'Bài 9. Giữ gìn máy tính').getByText(/Lau bụi màn hình/).waitFor()
    const body = lastCall(api, 'POST', '/admin/lessons').body
    assert.deepEqual(body, { curriculum_topic_id: 't1', code: 'A1-B9', title: 'Bài 9. Giữ gìn máy tính', sort_order: 3, content_md: '## Ghi nhớ\nLau bụi màn hình **nhẹ nhàng**.', cover_image_path: null })
    assert.ok((await studentCatalog(page)).includes('Bài 9. Giữ gìn máy tính'))
  })

  check('E2E-AC-12', 'Thêm bài học: mã sai / mã trùng → báo lỗi, form vẫn mở', async ({ page, context }) => {
    const { api } = await openGrade(context, page, 'grade=3&topic=t1')
    await page.getByRole('button', { name: '+ Thêm bài học' }).click()
    const dialog = page.getByRole('dialog', { name: 'Thêm bài học' })
    await dialog.getByLabel('Tên bài học').fill('Bài lỗi')
    await dialog.getByLabel('Mã bài').fill('A1 B9')
    await dialog.getByRole('button', { name: 'Lưu bài học' }).click()
    await dialog.getByRole('alert').filter({ hasText: 'Mã bài chỉ gồm chữ không dấu' }).waitFor()
    assert.equal(lastCall(api, 'POST', '/admin/lessons'), undefined)
    // Trùng mã ở chủ đề khác của cùng bộ sách cũng bị chặn ngay (F1-B1 thuộc chủ đề F1).
    await dialog.getByLabel('Mã bài').fill('f1-b1')
    await dialog.getByText('Mã này đã dùng cho bài "Em làm quen với phần mềm" (chủ đề F1).').waitFor()
    await dialog.getByLabel('Mã bài').fill('A1-B1')
    await dialog.getByRole('button', { name: 'Lưu bài học' }).click()
    await dialog.getByRole('alert').filter({ hasText: 'Mã bài "A1-B1" đã dùng cho bài "Các thành phần của máy tính"' }).waitFor()
    assert.equal(lastCall(api, 'POST', '/admin/lessons'), undefined)
  })

  check('E2E-AC-13', 'Soạn bài: nhập mã có sẵn → hiện tài liệu tham khảo, bấm chèn → nội dung được thêm', async ({ page, context }) => {
    await openGrade(context, page, 'grade=3&topic=t1')
    await page.getByRole('button', { name: '+ Thêm bài học' }).click()
    const dialog = page.getByRole('dialog', { name: 'Thêm bài học' })
    await dialog.getByLabel('Mã bài').fill('A1-B1')
    await dialog.getByRole('button', { name: 'Chèn đoạn trích vào cuối bài' }).click()
    const content = await dialog.getByLabel('Nội dung bài (Markdown)').inputValue()
    assert.match(content, /## Máy tính gồm những gì\?/)
    assert.match(content, /> Nguồn: SGK, tr\. 4–5/)
  })

  check('E2E-AC-14', 'Đóng form bài đang sửa dở: Hủy xác nhận → form vẫn mở; đồng ý → đóng', async ({ page, context }) => {
    await openGrade(context, page, 'grade=3&topic=t1')
    await page.getByRole('button', { name: '+ Thêm bài học' }).click()
    const dialog = page.getByRole('dialog', { name: 'Thêm bài học' })
    await dialog.getByLabel('Tên bài học').fill('Đang soạn dở')
    assert.equal(await confirmAnd(page, false, () => dialog.getByRole('button', { name: 'Hủy' }).click()), 'Bỏ các thay đổi chưa lưu?')
    await dialog.getByLabel('Tên bài học').waitFor()
    await confirmAnd(page, true, () => dialog.getByRole('button', { name: 'Đóng' }).click())
    await dialog.waitFor({ state: 'detached' })
  })

  check('E2E-AC-15', 'Sửa bài học: mã bị khóa, đổi tên + tải ảnh bìa → lưu đúng', async ({ page, context }) => {
    const { api } = await openGrade(context, page, 'grade=3&topic=t1')
    await lessonRow(page, 'Làm việc với máy tính').getByRole('button', { name: 'Sửa' }).click()
    const dialog = page.getByRole('dialog', { name: 'Sửa bài học' })
    assert.ok(await dialog.getByLabel('Mã bài').isDisabled())
    await dialog.getByLabel('Tên bài học').fill('Làm việc an toàn với máy tính')
    await dialog.locator('input[type=file]').first().setInputFiles({ name: 'bia.png', mimeType: 'image/png', buffer: PNG })
    await dialog.getByRole('img', { name: 'Ảnh bìa bài học' }).waitFor()
    await dialog.getByRole('button', { name: 'Lưu bài học' }).click()
    await dialog.waitFor({ state: 'detached' })
    await lessonRow(page, 'Làm việc an toàn với máy tính').waitFor()
    assert.ok(lastCall(api, 'POST', '/admin/uploads').body.data_base64.length > 0)
    const body = lastCall(api, 'PATCH', '/admin/lessons/lesson-a1-2').body
    assert.equal(body.title, 'Làm việc an toàn với máy tính')
    assert.equal(body.cover_image_path, 'lesson-images/upload-1.png')
  })

  check('E2E-AC-16', 'Ảnh bìa sai định dạng (GIF) → báo lỗi, không tải lên', async ({ page, context }) => {
    const { api } = await openGrade(context, page, 'grade=3&topic=t1')
    await lessonRow(page, 'Làm việc với máy tính').getByRole('button', { name: 'Sửa' }).click()
    const dialog = page.getByRole('dialog', { name: 'Sửa bài học' })
    await dialog.locator('input[type=file]').first().setInputFiles({ name: 'bia.gif', mimeType: 'image/gif', buffer: Buffer.from('GIF89a') })
    await dialog.getByRole('alert').filter({ hasText: 'Ảnh phải là PNG, JPG hoặc WEBP.' }).waitFor()
    assert.equal(lastCall(api, 'POST', '/admin/uploads'), undefined)
  })

  check('E2E-AC-17', 'Xem bài: hiện nội dung đã soạn và mục tiêu kiến thức; nút Sửa mở form', async ({ page, context }) => {
    const { api } = await openGrade(context, page, 'grade=3&topic=t1')
    api.admin.lessons.find((l) => l.id === 'lesson-a1-1').content_md = '## Bàn phím\nDùng để **gõ chữ**.'
    await page.reload({ waitUntil: 'domcontentloaded' })
    await lessonRow(page, 'Các thành phần của máy tính').getByRole('button', { name: 'Xem' }).click()
    const dialog = page.getByRole('dialog', { name: 'Các thành phần của máy tính' })
    await dialog.getByRole('heading', { name: 'Bàn phím' }).waitFor()
    await dialog.getByText('Bài này chưa gắn đơn vị kiến thức nào.').waitFor()
    await dialog.getByRole('button', { name: 'Sửa bài học' }).click()
    await page.getByRole('dialog', { name: 'Sửa bài học' }).waitFor()
  })

  check('E2E-AC-18', 'Ẩn bài học → biến mất ở phía học sinh; hiện cả bài đã ẩn → Khôi phục', async ({ page, context }) => {
    const { api } = await openGrade(context, page, 'grade=3&topic=t1')
    await confirmAnd(page, true, () => lessonRow(page, 'Làm việc với máy tính').getByRole('button', { name: 'Ẩn' }).click())
    await lessonRow(page, 'Làm việc với máy tính').waitFor({ state: 'detached' })
    assert.ok(lastCall(api, 'DELETE', '/admin/lessons/lesson-a1-2'))
    assert.ok(!(await studentCatalog(page)).includes('Làm việc với máy tính'))
    await page.getByLabel('Hiện cả bài đã ẩn').check()
    await lessonRow(page, 'Làm việc với máy tính').getByRole('button', { name: 'Khôi phục' }).click()
    await lessonRow(page, 'Làm việc với máy tính').getByRole('button', { name: 'Ẩn' }).waitFor()
    assert.deepEqual(lastCall(api, 'PATCH', '/admin/lessons/lesson-a1-2').body, { is_active: true })
    assert.ok((await studentCatalog(page)).includes('Làm việc với máy tính'))
  })

  check('E2E-AC-19', 'Lưu bài lỗi 500 → báo lỗi trong form, dữ liệu đã nhập còn nguyên', async ({ page, context }) => {
    const { api } = await openGrade(context, page, 'grade=3&topic=t1')
    api.admin.fail.set('POST /admin/lessons', 500)
    await page.getByRole('button', { name: '+ Thêm bài học' }).click()
    const dialog = page.getByRole('dialog', { name: 'Thêm bài học' })
    await dialog.getByLabel('Mã bài').fill('A1-B8')
    await dialog.getByLabel('Tên bài học').fill('Bài sẽ lỗi')
    await dialog.getByRole('button', { name: 'Lưu bài học' }).click()
    await dialog.getByRole('alert').filter({ hasText: 'Máy chủ gặp sự cố' }).waitFor()
    assert.equal(await dialog.getByLabel('Tên bài học').inputValue(), 'Bài sẽ lỗi')
  })

  check('E2E-AC-20', 'Nút ↑ ↓: đổi thứ tự chủ đề và bài; nút ở đầu / cuối bị khóa', async ({ page, context }) => {
    const { api } = await openGrade(context, page)
    await page.getByRole('button', { name: 'Kết nối tri thức' }).click()
    assert.ok(await page.getByRole('button', { name: 'Đưa chủ đề Thông tin và xử lý lên' }).isDisabled())
    await page.getByRole('button', { name: 'Cánh Diều' }).click()
    assert.ok(await page.getByRole('button', { name: 'Đưa chủ đề Máy tính và em lên' }).isDisabled())
    await page.getByRole('button', { name: 'Đưa chủ đề Giải quyết vấn đề lên' }).click()
    await page.getByRole('button', { name: 'Đưa chủ đề Giải quyết vấn đề lên' }).and(page.locator(':disabled')).waitFor()
    assert.deepEqual(lastCall(api, 'POST', '/admin/topics/t2/move').body, { direction: 'up' })
    const titles = await page.locator('article h3').allTextContents()
    assert.deepEqual(titles.slice(0, 2), ['Giải quyết vấn đề', 'Máy tính và em'])
    await topicCard(page, 'Máy tính và em').getByRole('button', { name: 'Xem bài học →' }).click()
    await page.getByRole('button', { name: 'Đưa bài Làm việc với máy tính lên' }).click()
    await page.getByRole('button', { name: 'Đưa bài Làm việc với máy tính lên' }).and(page.locator(':disabled')).waitFor()
    assert.deepEqual(lastCall(api, 'POST', `/admin/lessons/${'lesson-a1-2'}/move`).body, { direction: 'up' })
  })
})
