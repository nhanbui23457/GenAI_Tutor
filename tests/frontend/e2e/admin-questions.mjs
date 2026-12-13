// E2E quản trị: câu hỏi luyện tập (Tí Bot) và câu Vở bài tập (/admin/questions). API giả lập có trạng thái.
import { PNG } from './_admin-mock.mjs'
import { assert, confirmAnd, lastCall, loggedIn, origin, suite } from './_lib.mjs'

const LESSON_URL = '/admin/questions?grade=3&topic=CD%3AA1&lesson=lesson-a1-1'

async function openKind(context, page, kind) {
  const ctx = await loggedIn(context, page, { role: 'admin' })
  await page.goto(origin + LESSON_URL, { waitUntil: 'domcontentloaded' })
  await page.getByRole('button', { name: kind === 'practice' ? /Câu hỏi luyện tập/ : /Câu hỏi Vở bài tập/ }).click()
  return ctx
}
const row = (page, text) => page.locator('li').filter({ hasText: text })
const stat = (page, label) => page.locator('div.rounded-3xl').filter({ has: page.getByText(label, { exact: true }) }).locator('p.text-2xl')

async function newQuestion(page, title = 'Thêm câu hỏi') {
  await page.getByRole('button', { name: /^\+ Thêm câu hỏi/ }).click()
  return page.getByRole('dialog', { name: title })
}

process.exitCode = await suite('admin-questions', (check) => {
  check('E2E-AQ-01', 'Đi Lớp → Chủ đề → Bài → chọn loại câu hỏi', async ({ page, context }) => {
    await loggedIn(context, page, { role: 'admin' })
    await page.goto(origin + '/admin/questions', { waitUntil: 'domcontentloaded' })
    await page.getByRole('button', { name: /Xem chủ đề/ }).first().click()
    await page.getByRole('heading', { name: 'Câu hỏi Lớp 3' }).waitFor()
    await page.locator('article').filter({ hasText: 'Máy tính và em' }).getByRole('button', { name: 'Xem bài học →' }).click()
    await page.getByRole('button', { name: /Các thành phần của máy tính/ }).click()
    await page.getByRole('button', { name: /Câu hỏi luyện tập/ }).waitFor()
    await page.getByRole('button', { name: /Câu hỏi Vở bài tập/ }).waitFor()
    const url = new URL(page.url())
    assert.equal(url.searchParams.get('lesson'), 'lesson-a1-1')
  })

  /* ---------- Luyện tập ---------- */
  check('E2E-AQ-02', 'Luyện tập: danh sách câu, nhãn trạng thái, số liệu', async ({ page, context }) => {
    await openKind(context, page, 'practice')
    await row(page, 'Bộ phận nào dùng để gõ chữ?').getByText('Bản nháp').waitFor()
    await row(page, 'Màn hình dùng để hiển thị hình ảnh.').getByText('Đã duyệt').waitFor()
    assert.equal(await stat(page, 'Câu hỏi').textContent(), '2')
    assert.equal(await stat(page, 'Đã duyệt').textContent(), '1')
    // 1 câu Thông hiểu đã duyệt: chưa đủ 3/3/2 nên học sinh chưa luyện được.
    assert.equal(await stat(page, 'Học sinh luyện với Tí Bot').textContent(), 'Chưa mở')
    const readiness = page.getByRole('region', { name: 'Điều kiện luyện với Tí Bot' })
    await readiness.getByText('Cần thêm 3 câu Nhận biết, 2 câu Thông hiểu, 2 câu Vận dụng đã duyệt.', { exact: false }).waitFor()
    assert.equal(await readiness.locator('li').filter({ hasText: 'Thông hiểu' }).getByText('1/3').count(), 1)
  })

  check('E2E-AQ-03', 'Thêm câu trắc nghiệm đủ thông tin → lưu bản nháp + 3 gợi ý → Duyệt được', async ({ page, context }) => {
    const { api } = await openKind(context, page, 'practice')
    const dialog = await newQuestion(page)
    await dialog.getByLabel('Mức độ').selectOption({ label: 'Thông hiểu' })
    await dialog.getByLabel('Kiến thức chính').selectOption('ku-2')
    await dialog.getByLabel('Nội dung bài (Markdown)').fill('Thiết bị nào dùng để **di chuyển con trỏ**?')
    await dialog.getByLabel('Lựa chọn A').fill('Loa')
    await dialog.getByLabel('Lựa chọn B').fill('Chuột')
    await dialog.getByLabel('Lựa chọn C').fill('Máy in')
    await dialog.getByLabel('Chọn B là đáp án đúng').click()
    await dialog.getByPlaceholder('Vì sao đáp án này đúng?').fill('Chuột điều khiển con trỏ.')
    for (const [i, hint] of ['Nó nằm cạnh bàn phím', 'Có nút trái và phải', 'Con vật nhỏ'].entries()) await dialog.getByLabel(`Gợi ý cấp ${i + 1}`).fill(hint)
    await dialog.getByRole('button', { name: 'Lưu câu hỏi' }).click()
    await dialog.waitFor({ state: 'detached' })

    const created = lastCall(api, 'POST', '/admin/exercises').body
    assert.equal(created.question_type, 'multiple_choice')
    assert.equal(created.response_mode, 'single_choice')
    assert.equal(created.cognitive_level, 'understanding')
    assert.equal(created.primary_knowledge_unit_id, 'ku-2')
    assert.deepEqual(created.question_payload, { options: [{ id: 'A', text: 'Loa' }, { id: 'B', text: 'Chuột' }, { id: 'C', text: 'Máy in' }] })
    assert.deepEqual(created.answer_key, { kind: 'single_choice', option_id: 'B' })
    assert.deepEqual(lastCall(api, 'PUT', /\/hints$/).body.hints, ['Nó nằm cạnh bàn phím', 'Có nút trái và phải', 'Con vật nhỏ'])

    const item = row(page, 'Thiết bị nào dùng để di chuyển con trỏ ?')
    await item.getByText('Bản nháp').waitFor()
    await item.getByRole('button', { name: 'Duyệt' }).click()
    await item.getByText('Đã duyệt').waitFor()
    const readiness = page.getByRole('region', { name: 'Điều kiện luyện với Tí Bot' })
    await readiness.locator('li').filter({ hasText: 'Thông hiểu' }).getByText('2/3').waitFor()
  })

  for (const [id, type, fill, expected] of [
    ['E2E-AQ-04', 'Đúng / Sai', async (d) => { await d.getByRole('button', { name: '❌ Sai' }).click() }, { response_mode: 'boolean', answer_key: { kind: 'boolean', value: false } }],
    ['E2E-AQ-05', 'Điền đáp án', async (d) => { await d.getByLabel('Đáp án đúng', { exact: true }).fill('Bàn phím') }, { response_mode: 'short_text', answer_key: { kind: 'short_text', text: 'Bàn phím' } }],
    ['E2E-AQ-06', 'Sắp xếp thứ tự', async (d) => { for (const [i, t] of ['Bật máy', 'Đăng nhập', 'Mở phần mềm'].entries()) await d.getByLabel(`Bước ${i + 1}`).fill(t) }, { response_mode: 'ordering', answer_key: { kind: 'ordering', item_ids: ['S1', 'S2', 'S3'] } }],
    ['E2E-AQ-07', 'Nối cặp', async (d) => {
      await d.getByLabel('Cặp 1 bên trái').fill('Chuột'); await d.getByLabel('Cặp 1 bên phải').fill('Di chuyển con trỏ')
      await d.getByLabel('Cặp 2 bên trái').fill('Loa'); await d.getByLabel('Cặp 2 bên phải').fill('Phát âm thanh')
    }, { response_mode: 'matching', answer_key: { kind: 'matching', pairs: [{ left_id: 'L1', right_id: 'R1' }, { left_id: 'L2', right_id: 'R2' }] } }],
    ['E2E-AQ-08', 'Kéo thả theo thứ tự', async (d) => { for (const [i, t] of ['Mở nắp', 'Cắm điện'].entries()) await d.getByLabel(`Thẻ ${i + 1}`).fill(t) }, { response_mode: 'ordering', answer_key: { kind: 'ordering', item_ids: ['S1', 'S2'] } }],
    ['E2E-AQ-09', 'Tình huống', async (d) => { await d.getByLabel('Lựa chọn A').fill('Báo thầy cô'); await d.getByLabel('Lựa chọn B').fill('Tự sửa') }, { response_mode: 'single_choice', answer_key: { kind: 'single_choice', option_id: 'A' } }],
  ]) {
    check(id, `Thêm câu dạng "${type}" → gửi đúng định dạng đáp án`, async ({ page, context }) => {
      const { api } = await openKind(context, page, 'practice')
      const dialog = await newQuestion(page)
      await dialog.getByRole('button', { name: new RegExp(type) }).click()
      await dialog.getByLabel('Nội dung bài (Markdown)').fill(`Câu thử dạng ${type}`)
      await fill(dialog)
      await dialog.getByRole('button', { name: 'Lưu câu hỏi' }).click()
      await dialog.waitFor({ state: 'detached' })
      const body = lastCall(api, 'POST', '/admin/exercises').body
      assert.equal(body.response_mode, expected.response_mode)
      assert.deepEqual(body.answer_key, expected.answer_key)
      await row(page, `Câu thử dạng ${type}`).waitFor()
      assert.equal(lastCall(api, 'PUT', /\/hints$/), undefined, 'Không nhập gợi ý thì không gửi gợi ý')
    })
  }

  check('E2E-AQ-10', 'Thêm câu "Chọn hình": tải ảnh cho lựa chọn → gửi image_options có link ảnh', async ({ page, context }) => {
    const { api } = await openKind(context, page, 'practice')
    const dialog = await newQuestion(page)
    await dialog.getByRole('button', { name: /Chọn hình/ }).click()
    await dialog.getByLabel('Nội dung bài (Markdown)').fill('Hình nào là con chuột máy tính?')
    await dialog.getByLabel('Chọn ảnh cho lựa chọn A').setInputFiles({ name: 'chuot.png', mimeType: 'image/png', buffer: PNG })
    await dialog.getByRole('img', { name: 'Xem trước lựa chọn A' }).waitFor()
    await dialog.getByLabel('Lựa chọn B', { exact: true }).fill('🔊')
    await dialog.getByRole('button', { name: 'Lưu câu hỏi' }).click()
    await dialog.waitFor({ state: 'detached' })
    const body = lastCall(api, 'POST', '/admin/exercises').body
    assert.equal(body.response_mode, 'single_choice')
    assert.deepEqual(body.question_payload.image_options, [
      { id: 'A', label: 'Hình A', media_ref: '/api/v1/curriculum/images/upload-1.png' },
      { id: 'B', label: '🔊', media_ref: '🔊' },
    ])
  })

  check('E2E-AQ-11', 'Kiểm tra form: thiếu đề, thiếu lựa chọn, gợi ý không đủ 3 → báo lỗi, không gửi', async ({ page, context }) => {
    const { api } = await openKind(context, page, 'practice')
    const dialog = await newQuestion(page)
    const save = () => dialog.getByRole('button', { name: 'Lưu câu hỏi' }).click()
    const alert = dialog.getByRole('alert')
    await save()
    await alert.filter({ hasText: 'Hãy nhập đề bài.' }).waitFor()
    await dialog.getByLabel('Nội dung bài (Markdown)').fill('Đề bài')
    await dialog.getByLabel('Lựa chọn A').fill('Một')
    await save()
    await alert.filter({ hasText: 'Cần ít nhất 2 lựa chọn.' }).waitFor()
    await dialog.getByLabel('Lựa chọn B').fill('Hai')
    await dialog.getByLabel('Gợi ý cấp 1').fill('Chỉ một gợi ý')
    await save()
    await alert.filter({ hasText: 'Nhập đủ 3 gợi ý (hoặc để trống cả 3).' }).waitFor()
    assert.equal(lastCall(api, 'POST', '/admin/exercises'), undefined)
  })

  check('E2E-AQ-12', 'Duyệt câu thiếu gợi ý → hiện lỗi máy chủ, câu vẫn là bản nháp', async ({ page, context }) => {
    await openKind(context, page, 'practice')
    const item = row(page, 'Bộ phận nào dùng để gõ chữ?')
    await item.getByRole('button', { name: 'Duyệt' }).click()
    await page.getByRole('alert').filter({ hasText: 'Câu hỏi cần đủ ba gợi ý.' }).waitFor()
    await item.getByText('Bản nháp').waitFor()
  })

  check('E2E-AQ-13', 'Sửa câu đã duyệt: dạng câu bị khóa; lưu nội dung mới → quay về Bản nháp', async ({ page, context }) => {
    const { api } = await openKind(context, page, 'practice')
    await row(page, 'Màn hình dùng để hiển thị hình ảnh.').getByRole('button', { name: 'Sửa' }).click()
    const dialog = page.getByRole('dialog', { name: 'Sửa câu hỏi' })
    assert.ok(await dialog.getByRole('button', { name: /Trắc nghiệm/ }).isDisabled())
    assert.equal(await dialog.getByRole('button', { name: '✅ Đúng', exact: true }).getAttribute('aria-pressed'), 'true')
    await dialog.getByLabel('Nội dung bài (Markdown)').fill('Màn hình dùng để hiển thị chữ và hình.')
    await dialog.getByRole('button', { name: 'Lưu câu hỏi' }).click()
    await dialog.waitFor({ state: 'detached' })
    await row(page, 'Màn hình dùng để hiển thị chữ và hình.').getByText('Bản nháp').waitFor()
    const body = lastCall(api, 'PATCH', '/admin/exercises/ex-tf').body
    assert.equal(body.prompt_text, 'Màn hình dùng để hiển thị chữ và hình.')
    assert.equal('question_type' in body, false)
  })

  check('E2E-AQ-13b', 'Sửa câu: 3 gợi ý đã lưu được điền sẵn; không đổi gợi ý thì không gửi lại', async ({ page, context }) => {
    const { api } = await openKind(context, page, 'practice')
    await row(page, 'Màn hình dùng để hiển thị hình ảnh.').getByRole('button', { name: 'Sửa' }).click()
    const dialog = page.getByRole('dialog', { name: 'Sửa câu hỏi' })
    await page.waitForFunction(() => document.querySelector('[aria-label="Gợi ý cấp 3"]')?.value === 'g3')
    for (const [i, hint] of ['g1', 'g2', 'g3'].entries()) assert.equal(await dialog.getByLabel(`Gợi ý cấp ${i + 1}`).inputValue(), hint)
    await dialog.getByLabel('Nội dung bài (Markdown)').fill('Màn hình hiển thị hình ảnh và chữ.')
    await dialog.getByRole('button', { name: 'Lưu câu hỏi' }).click()
    await dialog.waitFor({ state: 'detached' })
    assert.equal(api.calls.some((c) => c.method === 'PUT' && /\/hints$/.test(c.path)), false)
  })

  check('E2E-AQ-14','Xem câu: hiện đáp án đúng và giải thích', async ({ page, context }) => {
    await openKind(context, page, 'practice')
    await row(page, 'Bộ phận nào dùng để gõ chữ?').getByRole('button', { name: 'Xem' }).click()
    const dialog = page.getByRole('dialog', { name: 'Câu 1' })
    await dialog.locator('li.border-emerald-400').filter({ hasText: 'Bàn phím' }).waitFor()
    await dialog.getByText('Bàn phím dùng để gõ chữ.').waitFor()
  })

  check('E2E-AQ-15', 'Lọc theo dạng và tìm câu hỏi', async ({ page, context }) => {
    await openKind(context, page, 'practice')
    await page.getByRole('button', { name: /Đúng \/ Sai/ }).first().click()
    await row(page, 'Màn hình').waitFor()
    assert.equal(await row(page, 'Bộ phận nào').count(), 0)
    await page.getByRole('button', { name: 'Tất cả dạng' }).click()
    await page.getByLabel('Tìm câu hỏi', { exact: true }).fill('gõ chữ')
    await row(page, 'Bộ phận nào').waitFor()
    assert.equal(await row(page, 'Màn hình').count(), 0)
  })

  check('E2E-AQ-16', 'Xóa câu: Hủy → giữ nguyên; đồng ý → biến mất', async ({ page, context }) => {
    const { api } = await openKind(context, page, 'practice')
    const item = row(page, 'Bộ phận nào dùng để gõ chữ?')
    await confirmAnd(page, false, () => item.getByRole('button', { name: 'Xóa' }).click())
    assert.equal(lastCall(api, 'DELETE', '/admin/exercises/ex-mc'), undefined)
    await confirmAnd(page, true, () => item.getByRole('button', { name: 'Xóa' }).click())
    await item.waitFor({ state: 'detached' })
    assert.equal(await stat(page, 'Câu hỏi').textContent(), '1')
  })

  /* ---------- Vở bài tập ---------- */
  check('E2E-AQ-17', 'Vở bài tập: hiện câu nguồn với nhãn Dữ liệu nguồn / Chấm tự động', async ({ page, context }) => {
    await openKind(context, page, 'workbook')
    const item = row(page, 'Em hãy chọn thiết bị dùng để di chuyển con trỏ.').first()
    await item.getByText('Dữ liệu nguồn').waitFor()
    await item.getByText('Chấm tự động').waitFor()
  })

  check('E2E-AQ-18', 'Thêm câu Vở bài tập: bắt buộc giải thích; lưu → nhãn Admin biên soạn', async ({ page, context }) => {
    const { api } = await openKind(context, page, 'workbook')
    const dialog = await newQuestion(page)
    assert.equal(await dialog.getByLabel('Kiến thức chính').count(), 0, 'Câu VBT không chọn kiến thức trong form')
    assert.equal(await dialog.getByLabel('Gợi ý cấp 1').count(), 0, 'Câu VBT không có gợi ý')
    await dialog.getByLabel('Nội dung bài (Markdown)').fill('Loa dùng để làm gì?')
    await dialog.getByLabel('Lựa chọn A').fill('Phát âm thanh')
    await dialog.getByLabel('Lựa chọn B').fill('Gõ chữ')
    await dialog.getByRole('button', { name: 'Lưu câu hỏi' }).click()
    await dialog.getByRole('alert').filter({ hasText: 'Hãy nhập giải thích' }).waitFor()
    await dialog.getByPlaceholder('Vì sao đáp án này đúng?').fill('Loa phát ra âm thanh.')
    await dialog.getByRole('button', { name: 'Lưu câu hỏi' }).click()
    await dialog.waitFor({ state: 'detached' })
    await row(page, 'Loa dùng để làm gì?').getByText('Admin biên soạn', { exact: true }).waitFor()
    assert.equal(lastCall(api, 'POST', '/admin/workbook/questions').body.lesson_id, 'lesson-a1-1')
    assert.equal(lastCall(api, 'POST', '/admin/exercises'), undefined)
  })

  check('E2E-AQ-19', 'Sửa câu Vở bài tập do admin tạo → PATCH /admin/workbook/questions/:id', async ({ page, context }) => {
    const { api } = await openKind(context, page, 'workbook')
    let dialog = await newQuestion(page)
    await dialog.getByRole('button', { name: /Điền đáp án/ }).click()
    await dialog.getByLabel('Nội dung bài (Markdown)').fill('Thiết bị gõ chữ là gì?')
    await dialog.getByLabel('Đáp án đúng', { exact: true }).fill('Bàn phím')
    await dialog.getByPlaceholder('Vì sao đáp án này đúng?').fill('Bàn phím có các phím chữ.')
    await dialog.getByRole('button', { name: 'Lưu câu hỏi' }).click()
    await dialog.waitFor({ state: 'detached' })
    const id = lastCall(api, 'POST', '/admin/workbook/questions') && api.admin.workbook.at(-1).id
    await row(page, 'Thiết bị gõ chữ là gì?').getByRole('button', { name: 'Sửa' }).click()
    dialog = page.getByRole('dialog', { name: 'Sửa câu hỏi' })
    assert.equal(await dialog.getByLabel('Đáp án đúng', { exact: true }).inputValue(), 'Bàn phím')
    await dialog.getByLabel('Đáp án đúng', { exact: true }).fill('bàn phím máy tính')
    await dialog.getByRole('button', { name: 'Lưu câu hỏi' }).click()
    await dialog.waitFor({ state: 'detached' })
    assert.deepEqual(lastCall(api, 'PATCH', `/admin/workbook/questions/${id}`).body.answer_key, { kind: 'short_text', text: 'bàn phím máy tính' })
  })

  check('E2E-AQ-20', 'Sửa câu nguồn: đổi nội dung và đáp án đúng → PATCH source-questions', async ({ page, context }) => {
    const { api } = await openKind(context, page, 'workbook')
    await row(page, 'Em hãy chọn thiết bị').first().getByRole('button', { name: 'Sửa' }).click()
    const dialog = page.getByRole('dialog', { name: 'Sửa câu hỏi' })
    const prompt = dialog.getByLabel('Nội dung bài (Markdown)')
    await prompt.waitFor()
    await prompt.fill('Thiết bị nào dùng để di chuyển con trỏ chuột?')
    await dialog.getByLabel('Lựa chọn b').fill('Bàn di chuột')
    await dialog.getByLabel('Đáp án đúng b').check()
    await dialog.getByRole('button', { name: 'Lưu thay đổi' }).click()
    await dialog.waitFor({ state: 'detached' })
    const body = lastCall(api, 'PATCH', '/admin/workbook/source-questions/wb-src-1').body
    assert.equal(body.prompt_text, 'Thiết bị nào dùng để di chuyển con trỏ chuột?')
    assert.deepEqual(body.rule.answer, ['b'])
    assert.equal(body.rule.options[1].text, 'Bàn di chuột')
    await row(page, 'Thiết bị nào dùng để di chuyển con trỏ chuột?').first().waitFor()
  })

  check('E2E-AQ-21', 'Xem câu nguồn → nút "Sửa nội dung" mở form sửa', async ({ page, context }) => {
    await openKind(context, page, 'workbook')
    await row(page, 'Em hãy chọn thiết bị').first().getByRole('button', { name: 'Xem' }).click()
    const view = page.getByRole('dialog', { name: 'Câu 1' })
    await view.getByText('Nguồn: VBT Tin học 3 Cánh Diều').waitFor()
    await view.getByRole('button', { name: 'Sửa nội dung' }).click()
    await page.getByRole('dialog', { name: 'Sửa câu hỏi' }).getByRole('button', { name: 'Lưu thay đổi' }).waitFor()
  })

  check('E2E-AQ-22', 'Gắn kiến thức cho câu nguồn rồi bỏ gắn', async ({ page, context }) => {
    const { api } = await openKind(context, page, 'workbook')
    const select = page.getByLabel('Kiến thức cho Câu 1')
    await select.selectOption('ku-2')
    await page.waitForFunction(() => !document.querySelector('[aria-label="Kiến thức cho Câu 1"]').disabled)
    assert.deepEqual(lastCall(api, 'PUT', '/admin/workbook/questions/wb-src-1/knowledge').body, { knowledge_unit_id: 'ku-2', confirmed: true })
    await select.selectOption('')
    await page.waitForFunction(() => !document.querySelector('[aria-label="Kiến thức cho Câu 1"]').disabled)
    assert.ok(lastCall(api, 'DELETE', '/admin/workbook/questions/wb-src-1/knowledge'))
    assert.equal(api.admin.workbook[0].knowledge_unit_id, null)
  })

  check('E2E-AQ-23', 'Xóa câu nguồn (đồng ý) → biến mất, gọi đúng endpoint', async ({ page, context }) => {
    const { api } = await openKind(context, page, 'workbook')
    const item = row(page, 'Em hãy chọn thiết bị').first()
    await confirmAnd(page, true, () => item.getByRole('button', { name: 'Xóa' }).click())
    await page.getByText('Bài này chưa có câu Vở bài tập.', { exact: false }).waitFor()
    assert.ok(lastCall(api, 'DELETE', '/admin/workbook/source-questions/wb-src-1'))
  })

  check('E2E-AQ-24', 'Lưu câu luyện tập lỗi 500 → lỗi trong form, form không đóng', async ({ page, context }) => {
    const { api } = await openKind(context, page, 'practice')
    api.admin.fail.set('POST /admin/exercises', 500)
    const dialog = await newQuestion(page)
    await dialog.getByRole('button', { name: /Đúng \/ Sai/ }).click()
    await dialog.getByLabel('Nội dung bài (Markdown)').fill('Câu sẽ lỗi')
    await dialog.getByRole('button', { name: 'Lưu câu hỏi' }).click()
    await dialog.getByRole('alert').filter({ hasText: 'Máy chủ gặp sự cố' }).waitFor()
    assert.equal(await dialog.getByLabel('Nội dung bài (Markdown)').inputValue(), 'Câu sẽ lỗi')
  })
})
