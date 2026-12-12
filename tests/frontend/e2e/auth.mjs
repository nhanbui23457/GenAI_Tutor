// E2E: đăng ký, đăng nhập, đăng xuất, đổi mật khẩu (API giả lập).
import { addUser, assert, expectPath, loggedIn, loginUi, mockApi, origin, suite, uniqueEmail } from './_lib.mjs'

async function register(page, { name = 'Bé Na', email, password = 'MatKhau123!', confirm = password }) {
  await page.goto(origin + '/register')
  await page.getByPlaceholder('Nhập họ và tên').fill(name)
  await page.getByPlaceholder('name@example.com').fill(email)
  await page.getByPlaceholder('Ít nhất 8 ký tự').fill(password)
  await page.getByPlaceholder('Nhập lại mật khẩu').fill(confirm)
  await page.getByRole('button', { name: 'Đăng ký', exact: true }).click()
}

process.exitCode = await suite('auth', (check) => {
  check('E2E-AU-01', 'Đăng ký hợp lệ → về /login, điền sẵn email, báo thành công', async ({ page, context }) => {
    await mockApi(context)
    const email = uniqueEmail()
    await register(page, { email })
    await expectPath(page, '/login')
    await page.getByText('Đăng ký thành công').waitFor()
    assert.equal(await page.getByLabel('Email').inputValue(), email)
  })

  check('E2E-AU-02', 'Đăng ký email đã tồn tại → báo lỗi, ở lại trang', async ({ page, context }) => {
    const api = await mockApi(context)
    const { email } = addUser(api)
    await register(page, { email })
    await page.getByRole('alert').filter({ hasText: 'Email đã được sử dụng.' }).waitFor()
    await expectPath(page, '/register')
  })

  check('E2E-AU-03', 'Đăng ký mật khẩu ngắn / không khớp → chặn ở client, không gọi API', async ({ page, context }) => {
    const api = await mockApi(context)
    await register(page, { email: uniqueEmail(), password: '1234567', confirm: '1234567' })
    // Ô mật khẩu có minLength=8 nên trình duyệt chặn trước; dù vậy cũng không được gọi API.
    await register(page, { email: uniqueEmail(), password: '12345678', confirm: '12345679' })
    await page.getByRole('alert').filter({ hasText: 'Mật khẩu xác nhận chưa khớp.' }).waitFor()
    assert.ok(!api.requests.includes('POST /auth/register'), 'Không được gọi API đăng ký')
  })

  check('E2E-AU-04', 'Đăng nhập sai mật khẩu → báo lỗi', async ({ page, context }) => {
    const api = await mockApi(context)
    const { email } = addUser(api)
    await loginUi(page, email, 'sai-mat-khau')
    await page.getByRole('alert').filter({ hasText: 'Email hoặc mật khẩu không đúng.' }).waitFor()
    await expectPath(page, '/login')
  })

  check('E2E-AU-05', 'Backend tắt → báo "Không kết nối được máy chủ"', async ({ page, context }) => {
    await mockApi(context, { offline: true })
    await loginUi(page, 'em@example.com', 'MatKhau123!')
    await page.getByRole('alert').filter({ hasText: 'Không kết nối được máy chủ' }).waitFor()
  })

  check('E2E-AU-06', 'Học sinh chưa có lớp → hiện popup chọn lớp, chọn xong vào trang lớp', async ({ page, context }) => {
    const api = await mockApi(context)
    const user = addUser(api, { name: 'Bé Bin', grade: null })
    await loginUi(page, user.email, user.password)
    const dialog = page.getByRole('dialog', { name: 'Bé Bin ơi, em học lớp mấy?' })
    await dialog.waitFor()
    await dialog.getByRole('button', { name: /Lớp 4/ }).click()
    await expectPath(page, '/lessons/4')
    await dialog.waitFor({ state: 'detached' })
    assert.ok(api.requests.includes('PATCH /profile'), 'Lớp đã chọn phải được lưu lên máy chủ')
  })

  check('E2E-AU-07', 'Học sinh đã có lớp → vào thẳng trang lớp, không hỏi lại', async ({ page, context }) => {
    await loggedIn(context, page, { grade: 3 })
    await expectPath(page, '/lessons/3')
    assert.equal(await page.getByRole('dialog').count(), 0)
  })

  check('E2E-AU-08', 'Đăng xuất → về /login, không vào lại được trang riêng', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.getByRole('button', { name: /^Tài khoản/ }).click()
    await page.getByRole('button', { name: 'Đăng xuất' }).click()
    await expectPath(page, '/login')
    await page.goto(origin + '/progress')
    await expectPath(page, '/about')
  })

  check('E2E-AU-09', 'F5 vẫn giữ đăng nhập (token trong sessionStorage)', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.reload()
    await page.getByRole('button', { name: 'Tài khoản Bé Na' }).waitFor()
  })

  check('E2E-AU-10', 'Đổi mật khẩu: sai mật khẩu hiện tại → báo lỗi, vẫn đăng nhập', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.goto(origin + '/profile')
    await page.getByRole('button', { name: /Đổi mật khẩu/ }).click()
    await page.getByLabel('Mật khẩu hiện tại').fill('khong-dung-1')
    await page.getByLabel('Mật khẩu mới (ít nhất 8 ký tự)').fill('MatKhauMoi1!')
    await page.getByLabel('Nhập lại mật khẩu mới').fill('MatKhauMoi1!')
    await page.getByRole('button', { name: 'Lưu mật khẩu' }).click()
    await page.getByRole('alert').filter({ hasText: 'Mật khẩu hiện tại không đúng.' }).waitFor()
    await expectPath(page, '/profile')
  })

  check('E2E-AU-11', 'Đổi mật khẩu đúng → đăng xuất, đăng nhập lại bằng mật khẩu mới', async ({ page, context }) => {
    const { user } = await loggedIn(context, page)
    await page.goto(origin + '/profile')
    await page.getByRole('button', { name: /Đổi mật khẩu/ }).click()
    await page.getByLabel('Mật khẩu hiện tại').fill(user.password)
    await page.getByLabel('Mật khẩu mới (ít nhất 8 ký tự)').fill('MatKhauMoi1!')
    await page.getByLabel('Nhập lại mật khẩu mới').fill('MatKhauMoi1!')
    await page.getByRole('button', { name: 'Lưu mật khẩu' }).click()
    await expectPath(page, '/login')
    await page.getByText('Đã đổi mật khẩu').waitFor()
    await loginUi(page, user.email, 'MatKhauMoi1!')
    await expectPath(page, '/lessons/3')
  })
})
