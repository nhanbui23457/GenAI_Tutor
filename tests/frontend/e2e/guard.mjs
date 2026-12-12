// E2E: phân quyền, chuyển hướng URL cũ, 404, responsive.
import { addUser, assert, expectPath, loggedIn, mockApi, origin, suite } from './_lib.mjs'

const PRIVATE = ['/', '/lessons/3', '/progress', '/review', '/profile', '/ai-tutor', '/learn/lesson-a1-1']

process.exitCode = await suite('guard', (check) => {
  check('E2E-GD-01', 'Khách vào mọi trang riêng → bị đưa về /about', async ({ page, context }) => {
    await mockApi(context)
    for (const path of PRIVATE) {
      await page.goto(origin + path)
      await expectPath(page, '/about')
    }
  })

  check('E2E-GD-02', 'Khách vào /admin → về /about', async ({ page, context }) => {
    await mockApi(context)
    await page.goto(origin + '/admin/students')
    await expectPath(page, '/about')
  })

  check('E2E-GD-03', 'Khách mở /progress → đăng nhập → quay lại đúng /progress', async ({ page, context }) => {
    const api = await mockApi(context)
    const user = addUser(api, { grade: 3 })
    await page.goto(origin + '/progress')
    await expectPath(page, '/about')
    await page.getByRole('link', { name: 'Đăng nhập' }).first().click()
    await page.getByLabel('Email').fill(user.email)
    await page.getByPlaceholder('Nhập mật khẩu').fill(user.password)
    await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click()
    await expectPath(page, '/progress')
  })

  check('E2E-GD-04', 'Học sinh vào /admin → bị chặn, không thấy dữ liệu quản trị', async ({ page, context }) => {
    const { api } = await loggedIn(context, page)
    for (const path of ['/admin', '/admin/lessons', '/admin/questions', '/admin/students']) {
      await page.goto(origin + path)
      await page.getByRole('alert').filter({ hasText: 'Bạn không có quyền truy cập khu vực quản trị.' }).waitFor()
    }
    assert.ok(!api.requests.some((item) => item.startsWith('GET /admin/')), 'Không được gọi API quản trị')
  })

  check('E2E-GD-05', 'Học sinh không thấy mục "Quản trị" trong menu', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.getByRole('button', { name: /^Tài khoản/ }).click()
    await page.getByRole('link', { name: 'Hồ sơ cá nhân' }).waitFor()
    assert.equal(await page.getByRole('link', { name: 'Quản trị' }).count(), 0)
  })

  check('E2E-GD-06', 'Token hết hạn → bị đăng xuất khi tải lại', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.evaluate(() => sessionStorage.setItem('genai-token-expires-at', String(Date.now() - 1000)))
    await page.reload()
    await expectPath(page, '/about')
    assert.equal(await page.evaluate(() => sessionStorage.getItem('genai-access-token')), null)
  })

  check('E2E-GD-07', 'URL cũ /lessons/computer-parts → chuyển sang /learn/...', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.goto(origin + '/lessons/computer-parts?lesson_id=lesson-a1-1')
    await expectPath(page, '/learn/lesson-a1-1')
    await page.goto(origin + '/lessons/computer-parts/exercises?lesson_id=lesson-a1-1')
    await expectPath(page, '/learn/lesson-a1-1/practice')
    await page.goto(origin + '/lessons/computer-parts')
    await expectPath(page, '/lessons/3')
  })

  check('E2E-GD-08', 'Chuyển hướng /students → /admin/students, /admin/grades → /admin', async ({ page, context }) => {
    await loggedIn(context, page, { role: 'admin' })
    await page.goto(origin + '/students')
    await expectPath(page, '/admin/students')
    await page.goto(origin + '/admin/grades')
    await expectPath(page, '/admin')
  })

  check('E2E-GD-09', 'Đường dẫn không tồn tại → trang 404, nút về trang học tập', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.goto(origin + '/khong-co-trang-nay')
    await page.getByRole('heading', { name: 'Không tìm thấy trang' }).waitFor()
    await page.getByRole('link', { name: 'Về trang học tập' }).click()
    await expectPath(page, '/lessons/3')
  })

  check('E2E-GD-10', 'Lớp không hợp lệ /lessons/9 → về trang chủ', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.goto(origin + '/lessons/9')
    await expectPath(page, '/')
  })

  for (const [label, viewport] of [['desktop', { width: 1280, height: 900 }], ['mobile', { width: 375, height: 812 }]]) {
    check(`E2E-GD-11-${label}`, `Không cuộn ngang ở ${viewport.width}px (trang chủ, lớp, chủ đề, gia sư, tiến độ)`, async ({ page, context }) => {
      await loggedIn(context, page)
      for (const path of ['/', '/lessons/3', '/lessons/3/A1?series=CD', '/ai-tutor', '/progress', '/profile', '/login', '/about']) {
        await page.goto(origin + path)
        await page.waitForLoadState('networkidle')
        const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
        assert.ok(overflow <= 1, `${path} tràn ngang ${overflow}px`)
      }
    }, { viewport })
  }

  check('E2E-GD-12', 'Mobile: menu tài khoản có các mục bị ẩn trên thanh tiêu đề', async ({ page, context }) => {
    await loggedIn(context, page)
    await page.getByRole('button', { name: /^Tài khoản/ }).click()
    for (const name of ['Bài học của em', 'Gia sư của em', 'Tiến độ học tập', 'Ôn luyện']) {
      assert.ok(await page.getByRole('link', { name, exact: true }).isVisible(), `Thiếu mục ${name}`)
    }
  }, { viewport: { width: 375, height: 812 } })
})
