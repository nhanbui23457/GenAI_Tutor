import { api } from './api'
import { isSupportedGrade, readSavedGrade, saveGrade } from './grades'

/*
 * Đồng bộ hồ sơ (tên, lớp) với máy chủ qua GET/PATCH /profile.
 * Trình duyệt vẫn giữ một bản lớp đã chọn (lib/grades.ts) để mọi trang đọc ngay
 * được; máy chủ là bản chính để đổi máy không mất. Khi API lỗi (ví dụ CSDL chưa
 * có migration 007) thì im lặng dùng bản trên trình duyệt như trước.
 */

const PULL_TIMEOUT_MS = 3000
// Trường học: chưa có ô nhập trên giao diện, giữ nguyên giá trị trên máy chủ khi lưu.
const schools = new Map<string, string>()

/** Đọc hồ sơ trên máy chủ; có lớp thì ghi vào trình duyệt. Trả true nếu đọc được. */
export async function pullProfile(studentId: string): Promise<boolean> {
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), PULL_TIMEOUT_MS)
  try {
    const profile = await api.profile(controller.signal)
    schools.set(studentId, profile.school)
    const grade = String(profile.grade_level ?? '')
    if (isSupportedGrade(grade)) saveGrade(studentId, grade)
    return true
  } catch {
    return false
  } finally {
    window.clearTimeout(timer)
  }
}

/** Lưu tên + lớp lên máy chủ. Máy chủ bắt buộc có lớp 3–5 nên chưa chọn lớp thì không gửi. */
export async function pushProfile(studentId: string, name: string, grade = readSavedGrade(studentId)): Promise<boolean> {
  if (!isSupportedGrade(grade) || !name.trim()) return false
  try {
    const saved = await api.saveProfile({ name: name.trim(), grade_level: Number(grade), school: schools.get(studentId) ?? '' })
    schools.set(studentId, saved.school)
    return true
  } catch {
    return false
  }
}

/** Chọn lớp: ghi ngay trên trình duyệt, rồi gửi lên máy chủ ở nền nếu lớp thay đổi. */
export function chooseGrade(studentId: string | undefined, name: string, grade: string) {
  if (!studentId || !isSupportedGrade(grade)) return
  const changed = readSavedGrade(studentId) !== grade
  saveGrade(studentId, grade)
  if (changed) void pushProfile(studentId, name, grade)
}
