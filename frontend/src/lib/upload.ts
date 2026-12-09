import { api } from './api'

/** Giới hạn giống backend (services/lesson_media.py): PNG / JPEG / WebP, tối đa 2 MB. */
const MAX_BYTES = 2_000_000
const TYPES = new Set(['image/png', 'image/jpeg', 'image/webp'])

/** Mã hóa base64, bỏ phần "data:image/...;base64," mà FileReader thêm vào. */
function toBase64(file: File) {
  return new Promise<string>((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result).replace(/^data:[^,]*,/, ''))
    reader.onerror = () => reject(new Error('Không đọc được file ảnh.'))
    reader.readAsDataURL(file)
  })
}

/** Tải ảnh bài học lên POST /admin/uploads. Trả path (lưu vào cover_image_path) và url (để hiển thị / chèn). */
export async function uploadLessonImage(file: File) {
  if (!TYPES.has(file.type)) throw new Error('Ảnh phải là PNG, JPG hoặc WEBP.')
  if (file.size > MAX_BYTES) throw new Error('Ảnh tối đa 2 MB.')
  return api.admin.uploadImage(await toBase64(file))
}

/** cover_image_path ("lesson-images/<uuid>.png") → URL xem ảnh do backend phục vụ. */
export const coverUrl = (path: string | null) => (path ? `/api/v1/curriculum/images/${path.split('/').pop()}` : null)
