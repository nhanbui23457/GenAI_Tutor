import type { Student } from './api'
import { readSavedGrade } from './grades'

// Mọi đường dẫn của ứng dụng tập trung ở đây; các trang không tự ghép URL.
const enc = encodeURIComponent
const withQuery = (path: string, query: Record<string, string | null | undefined>) => {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query)) if (value) params.set(key, value)
  const text = params.toString()
  return text ? `${path}?${text}` : path
}

export const paths = {
  home: '/',
  login: '/login',
  register: '/register',
  about: '/about',
  progress: '/progress',
  review: '/review',
  profile: '/profile',
  aiTutor: '/ai-tutor',
  aiTutorSession: (sessionId: string) => withQuery('/ai-tutor', { chat_key: sessionId, session_id: sessionId }),
  grade: (grade: number | string, series?: string | null) => withQuery(`/lessons/${grade}`, { series }),
  topic: (grade: number | string, topicCode: string, series?: string | null) => withQuery(`/lessons/${grade}/${enc(topicCode)}`, { series }),
  lesson: (lessonId: string, sessionId?: string | null) => withQuery(`/learn/${enc(lessonId)}`, { session_id: sessionId }),
  practice: (lessonId: string) => `/learn/${enc(lessonId)}/practice`,
  workbook: (lessonId: string) => `/learn/${enc(lessonId)}/workbook`,
  practicePlay: (lessonId: string, sessionId?: string | null) => withQuery(`/learn/${enc(lessonId)}/practice/play`, { session_id: sessionId }),
  practiceResult: (lessonId: string, sessionId?: string | null) => withQuery(`/learn/${enc(lessonId)}/practice/result`, { session: sessionId }),
  admin: '/admin',
  adminGrades: '/admin/grades',
  adminLessons: '/admin/lessons',
  adminQuestions: '/admin/questions',
  adminStudents: '/admin/students',
}

/** Trang "nhà" của mỗi người: admin về khu quản trị, học sinh về lớp đã chọn. */
export function homeFor(student: Student | null) {
  if (student?.role === 'admin') return paths.admin
  const grade = readSavedGrade(student?.id)
  return grade ? paths.grade(grade) : paths.home
}

const ADMIN_PATH = /^\/admin(\/|$|\?)/
const AUTH_PAGES = /^\/(login|register)(\/|$|\?)/

/**
 * Admin đăng nhập xong luôn vào thẳng /admin.
 * Học sinh quay lại đường dẫn nội bộ an toàn đang mở dở, không bao giờ vào /admin.
 */
export function afterLoginPath(from: unknown, student: Student | null) {
  if (student?.role === 'admin') return paths.admin
  if (typeof from === 'string' && from.startsWith('/') && !from.startsWith('//') && !AUTH_PAGES.test(from) && !ADMIN_PATH.test(from)) {
    return from
  }
  return homeFor(student)
}
