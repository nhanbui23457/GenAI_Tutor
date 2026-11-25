import { Navigate, useLocation } from 'react-router-dom'
import { paths } from '../lib/routes'

/**
 * Giữ cho link cũ dạng /lessons/computer-parts/... (lesson_id nằm trong query)
 * vẫn mở được, bằng cách chuyển sang URL mới /learn/:lessonId/...
 */
export default function LegacyLessonRedirect() {
  const { pathname, search } = useLocation()
  const query = new URLSearchParams(search)
  const lessonId = query.get('lesson_id')
  const sessionId = query.get('session_id') ?? query.get('session')
  const rest = pathname.replace(/^\/lessons\/computer-parts\/?/, '')

  if (!lessonId) return <Navigate to={paths.grade(3)} replace />

  let target = paths.lesson(lessonId, sessionId)
  if (/(^|\/)result$/.test(rest)) target = paths.practiceResult(lessonId, sessionId)
  else if (/^exercises\/[^/]+$/.test(rest)) target = paths.practicePlay(lessonId, sessionId)
  else if (rest === 'exercises') target = sessionId ? paths.practicePlay(lessonId, sessionId) : paths.practice(lessonId)

  return <Navigate to={target} replace />
}
