// Backend chưa có API sửa hồ sơ, nên tên em tự đặt được lưu trên trình duyệt
// (theo từng tài khoản) và thay cho tên trong tài khoản ở mọi nơi hiển thị.
const PREFIX = 'genai-display-name:'
export const MAX_NAME_LENGTH = 80

export function readDisplayName(studentId: string | undefined) {
  if (!studentId) return ''
  try { return localStorage.getItem(`${PREFIX}${studentId}`)?.trim() ?? '' } catch { return '' }
}

export function saveDisplayName(studentId: string, name: string | null) {
  try {
    const value = name?.trim()
    if (value) localStorage.setItem(`${PREFIX}${studentId}`, value.slice(0, MAX_NAME_LENGTH))
    else localStorage.removeItem(`${PREFIX}${studentId}`)
  } catch { /* Không lưu được thì vẫn dùng tên trong tài khoản. */ }
}
