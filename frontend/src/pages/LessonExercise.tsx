import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import ExerciseQuestionRenderer from '../components/exercises/ExerciseQuestionRenderer'
import LessonContent from '../components/LessonContent'
import type { ExerciseAnswer, ExerciseQuestion } from '../components/exercises/types'
import type { PracticeQuestionStatus, TutorAnswer, TutorQuestion } from '../lib/api'
import { answerDigest, instantCheckSupported } from '../lib/instantCheck'
import { paths } from '../lib/routes'
import { useLesson } from '../lib/useLesson'
import { useTutorSession } from '../lib/useTutorSession'

function toQuestion(source: TutorQuestion): ExerciseQuestion {
  const payload = source.question_payload
  const base = { id: source.session_exercise_id, title: source.prompt_text, instruction: source.instruction ?? undefined, answer: '' }
  switch (source.question_type) {
    case 'multiple_choice':
    case 'scenario': {
      const options = 'options' in payload ? payload.options : []
      return { ...base, type: source.question_type === 'scenario' ? 'scenario' : 'multiple-choice', options: options.map((item) => item.text), optionIds: options.map((item) => item.id), scenario: source.question_type === 'scenario' ? source.prompt_text : undefined }
    }
    case 'true_false':
      return { ...base, type: 'true-false', backendBoolean: true }
    case 'image': {
      const images = 'image_options' in payload ? payload.image_options : []
      return { ...base, type: 'image-selection', imageOptions: images.map((item) => ({ id: item.id, label: item.label, emoji: item.media_ref })) }
    }
    case 'matching': {
      const leftItems = 'left_items' in payload ? payload.left_items : []
      const rightItems = 'right_items' in payload ? payload.right_items : []
      return { ...base, type: 'matching', matchItems: { leftItems, rightItems } }
    }
    case 'drag_drop':
    case 'ordering': {
      const items = 'items' in payload ? payload.items : []
      return { ...base, type: source.question_type === 'drag_drop' ? 'drag-and-drop' : 'sequence-order', items: items.map((item) => item.text), itemIds: items.map((item) => item.id) }
    }
    case 'fill_answer':
      return { ...base, type: 'fill-answer' }
  }
}

function toBackendAnswer(question: TutorQuestion, answer: ExerciseAnswer): TutorAnswer | null {
  switch (question.response_mode) {
    case 'single_choice':
      return typeof answer === 'string' && answer ? { kind: 'single_choice', option_id: answer } : null
    case 'boolean':
      return answer === 'true' || answer === 'false' ? { kind: 'boolean', value: answer === 'true' } : null
    case 'matching': {
      if (!Array.isArray(answer)) return null
      const left = 'left_items' in question.question_payload ? question.question_payload.left_items : []
      const rightIds = 'right_items' in question.question_payload ? new Set(question.question_payload.right_items.map((item) => item.id)) : new Set<string>()
      if (answer.length !== left.length || answer.some((id) => !rightIds.has(id)) || new Set(answer).size !== left.length) return null
      return { kind: 'matching', pairs: left.map((item, index) => ({ left_id: item.id, right_id: answer[index] })) }
    }
    case 'ordering':
      return Array.isArray(answer) && answer.length > 0 ? { kind: 'ordering', item_ids: answer } : null
    case 'short_text':
      return typeof answer === 'string' && answer.trim() ? { kind: 'short_text', text: answer } : null
  }
}

// Việc cần gửi lên máy chủ, xếp hàng theo thứ tự em bấm. Kết quả đúng/sai đã hiện ngay trên
// trang; hàng đợi chỉ lưu lại tiến độ nên em không phải chờ.
type Op =
  | { kind: 'answer'; exerciseId: string; value: ExerciseAnswer }
  | { kind: 'goto'; exerciseId: string }
  | { kind: 'finish' }
// Các lần em trả lời câu này mà máy chủ có thể chưa lưu xong. base = số lần máy chủ đã biết lúc em
// bấm lần đầu, nên "đang chờ lưu" khi base + results.length > attempt_no của máy chủ.
type LocalAttempts = { baseAttempts: number; baseWrong: number; results: boolean[]; lastValue: string }

const STATUS_STYLE: Record<PracticeQuestionStatus['status'], { cls: string; label: string }> = {
  correct: { cls: 'border-[#7FCFA0] bg-[#E7F5ED] text-[#24734B]', label: 'đã đúng' },
  revealed: { cls: 'border-[#7FCFA0] bg-[#E7F5ED] text-[#24734B]', label: 'đã xem đáp án' },
  in_progress: { cls: 'border-[#F3D48A] bg-[#FFF5DC] text-[#9A6B00]', label: 'đang làm' },
  not_started: { cls: 'border-[#D8E5F7] bg-white text-[#5A7192]', label: 'chưa làm' },
}
const isDone = (status: PracticeQuestionStatus['status']) => status === 'correct' || status === 'revealed'

export default function LessonExercise() {
  const { lessonId = '' } = useParams<{ lessonId: string }>()
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const { lesson, loading: lessonLoading } = useLesson(lessonId)
  const tutor = useTutorSession('practice', lesson ? lessonId : '', `Luyện tập: ${lesson?.title ?? 'Bài học'}`, searchParams.get('session_id') ?? undefined)
  const { act } = tutor
  const [answerState, setAnswerState] = useState<{ exerciseId: string | null; value: ExerciseAnswer }>({ exerciseId: null, value: '' })
  const started = useRef(false)
  const resultOpened = useRef(false)
  const learning = tutor.state?.mode === 'practice' ? tutor.state.learning : null
  const question = learning?.current_question ? toQuestion(learning.current_question) : null
  const currentExerciseId = learning?.current_session_exercise_id ?? null
  const answer = answerState.exerciseId === currentExerciseId ? answerState.value : undefined
  const allowed = (action: Parameters<typeof act>[0]) => !!tutor.state?.can_send && tutor.state.allowed_actions.includes(action) && !tutor.busy
  const canStart = allowed('practice_start')

  useEffect(() => {
    if (!tutor.state?.session_id || searchParams.get('session_id') === tutor.state.session_id) return
    const next = new URLSearchParams(searchParams)
    next.set('session_id', tutor.state.session_id)
    setSearchParams(next, { replace: true })
  }, [searchParams, setSearchParams, tutor.state?.session_id])

  useEffect(() => {
    if (learning?.phase !== 'not_started' || started.current || !canStart) return
    started.current = true
    void act('practice_start')
  }, [act, canStart, learning?.phase])

  useEffect(() => {
    if (learning?.phase === 'completed' && tutor.state && !resultOpened.current) {
      resultOpened.current = true
      navigate(paths.practiceResult(lessonId, tutor.state.session_id), {
        replace: true,
        state: { backendSummary: learning.summary, completedCount: learning.completed_count, totalCount: learning.questions?.length || undefined },
      })
    }
  }, [learning, lessonId, navigate, tutor.state])

  const retryPending = () => void tutor.retry()
  // Câu một lựa chọn / đúng–sai / chọn hình: chọn là nộp luôn. Nối cặp, sắp xếp, điền chữ
  // vẫn cần nút gửi vì em phải làm xong cả câu mới nộp được.
  const instantSubmit = !!learning?.current_question && ['single_choice', 'boolean'].includes(learning.current_question.response_mode)
  const serverResolved = !!learning?.question_phase?.startsWith('resolved_')
  const serverWrong = learning ? Math.max(0, learning.attempt_no - (learning.last_attempt?.is_correct ? 1 : 0)) : 0

  const [queue, setQueue] = useState<Op[]>([])
  const [local, setLocal] = useState<Record<string, LocalAttempts>>({})
  const [grading, setGrading] = useState(false)
  const [confirmFinish, setConfirmFinish] = useState(false)
  const hashing = useRef(false)
  // Có mã băm đáp án thì trang tự chấm ngay; không có (máy chủ cũ / trình duyệt thiếu Web Crypto)
  // thì để máy chủ chấm và hiện "đang kiểm tra" như trước.
  const digests = learning?.instant_check?.answer_digests
  const instant = !!digests?.length && instantCheckSupported()

  const mine = currentExerciseId ? local[currentExerciseId] : undefined
  const pendingLocal = !!mine && learning ? mine.baseAttempts + mine.results.length > learning.attempt_no : false
  const lastCorrect = pendingLocal ? mine!.results.at(-1)! : learning?.last_attempt?.is_correct
  const hasResult = pendingLocal || !!learning?.last_attempt
  const wrongCount = pendingLocal ? mine!.baseWrong + mine!.results.filter((ok) => !ok).length : serverWrong
  const resolved = serverResolved || (pendingLocal && lastCorrect === true)
  const pendingGoto = [...queue].reverse().find((op) => op.kind === 'goto')
  const finishing = queue.some((op) => op.kind === 'finish')
  const navigating = !!pendingGoto || finishing
  // Chế độ máy chủ chấm: câu trả lời đang chờ của câu này.
  const serverChecking = !instant && (grading || queue.some((op) => op.kind === 'answer' && op.exerciseId === currentExerciseId))

  // Hàng số câu 1–8: lấy trạng thái từ máy chủ, câu đang làm thì lấy kết quả vừa chấm trên trang.
  const statuses: PracticeQuestionStatus[] = (learning?.questions ?? []).map((item) => {
    if (item.session_exercise_id !== currentExerciseId || !pendingLocal) return item
    return { ...item, status: lastCorrect ? 'correct' : 'in_progress' }
  })
  const unfinished = statuses.filter((item) => !isDone(item.status)).length
  const navTarget = pendingGoto?.kind === 'goto' ? pendingGoto.exerciseId : currentExerciseId
  // "Câu tiếp theo": câu chưa xong kế tiếp (quay vòng); không còn câu nào khác thì ẩn nút.
  const nextTarget = (() => {
    const index = statuses.findIndex((item) => item.session_exercise_id === navTarget)
    if (index < 0) return null
    for (let step = 1; step < statuses.length; step += 1) {
      const item = statuses[(index + step) % statuses.length]
      if (!isDone(item.status)) return item
    }
    return null
  })()

  const enqueue = (op: Op) => setQueue((items) => {
    // Bấm chuyển câu liên tiếp: chỉ giữ lần chuyển cuối cùng.
    if (op.kind === 'goto' && items.at(-1)?.kind === 'goto') return [...items.slice(0, -1), op]
    return [...items, op]
  })
  const goTo = (exerciseId: string) => {
    if (finishing || exerciseId === navTarget) return
    enqueue({ kind: 'goto', exerciseId })
  }

  const submit = (value: ExerciseAnswer | undefined = answer) => {
    const exerciseId = currentExerciseId
    const current = learning?.current_question
    if (!exerciseId || !current || !learning || resolved || navigating) return
    const studentAnswer = toBackendAnswer(current, value ?? '')
    if (!studentAnswer) return
    if (!instant) {
      if (serverChecking) return
      enqueue({ kind: 'answer', exerciseId, value: value ?? '' })
      return
    }
    const key = JSON.stringify(value)
    // Bấm lại đúng lựa chọn vừa sai thì không tính thêm một lần sai.
    if (hashing.current || (pendingLocal && mine?.lastValue === key && !lastCorrect)) return
    if (!pendingLocal && learning.last_attempt && !learning.last_attempt.is_correct && JSON.stringify(learning.last_attempt.student_answer) === JSON.stringify(studentAnswer)) return
    hashing.current = true
    void answerDigest(exerciseId, studentAnswer).then((digest) => {
      const correct = digests!.includes(digest)
      setLocal((all) => {
        const before = all[exerciseId]
        const base = before ?? { baseAttempts: learning.attempt_no, baseWrong: serverWrong, results: [], lastValue: '' }
        return { ...all, [exerciseId]: { ...base, results: [...base.results, correct], lastValue: key } }
      })
      enqueue({ kind: 'answer', exerciseId, value: value ?? '' })
    }).finally(() => { hashing.current = false })
  }
  const chooseAnswer = (value: ExerciseAnswer) => {
    if (resolved || navigating || serverChecking) return
    setAnswerState({ exerciseId: currentExerciseId, value })
    if (instantSubmit) submit(value)
  }

  // Một hàng đợi duy nhất gửi lên máy chủ, mỗi lúc một thao tác: (1) mở gợi ý tới mức em đã có
  // trên trang (sai lần 1 → mức 1, sai lần 2 → mức 2, sai lần 3 → mức 3); (2) cho chọn lại sau lần
  // sai (retry_answer); (3) gửi câu trả lời / chuyển câu / nộp bài theo đúng thứ tự em bấm.
  const acting = useRef(false)
  useEffect(() => {
    if (!learning || acting.current || !tutor.state?.can_send || tutor.busy || learning.phase !== 'in_progress') return
    const exerciseId = learning.current_session_exercise_id
    const actions = tutor.state.allowed_actions
    const head = queue[0]
    const pop = () => setQueue((items) => (items[0] === head ? items.slice(1) : items))
    let run: (() => Promise<unknown>) | null = null
    if (learning.current_question && exerciseId && !serverResolved && learning.hint_level < Math.min(3, serverWrong) && actions.includes('request_hint')) {
      run = () => act('request_hint', { session_exercise_id: exerciseId })
    } else if (head?.kind === 'answer') {
      const studentAnswer = learning.current_question ? toBackendAnswer(learning.current_question, head.value) : null
      if (head.exerciseId !== exerciseId || serverResolved || !studentAnswer) run = async () => pop()
      else if (actions.includes('retry_answer')) run = () => act('retry_answer', { session_exercise_id: exerciseId! })
      else if (actions.includes('submit_answer')) run = async () => {
        pop()
        setGrading(true)
        try { await act('submit_answer', { session_exercise_id: exerciseId!, student_answer: studentAnswer }) } finally { setGrading(false) }
      }
    } else if (head?.kind === 'goto') {
      // Chỉ bỏ thao tác khỏi hàng SAU khi máy chủ trả lời: trong lúc chờ trang vẫn hiện
      // "Đang mở câu…", không hiện lại câu cũ (em tưởng bấm hỏng rồi bấm lần nữa).
      if (head.exerciseId === exerciseId) run = async () => pop()
      else if (actions.includes('go_to')) run = async () => { try { await act('go_to', { session_exercise_id: head.exerciseId }) } finally { pop() } }
    } else if (head?.kind === 'finish') {
      if (actions.includes('finish_practice')) run = async () => { try { await act('finish_practice') } finally { pop() } }
    }
    if (!run) return
    acting.current = true
    void run().finally(() => { acting.current = false })
  }, [act, learning, queue, serverResolved, serverWrong, tutor.busy, tutor.state])

  const sessionId = learning?.current_session_exercise_id ?? undefined
  const questionNo = learning ? learning.current_sequence_no ?? learning.completed_count + 1 : null
  const targetNo = statuses.find((item) => item.session_exercise_id === navTarget)?.sequence_no ?? questionNo
  // Đang tải bài học, hoặc phiên luyện tập chưa sẵn sàng mà cũng chưa báo lỗi.
  const loading = lessonLoading || (!!lesson && !tutor.state && !tutor.error)
  const noQuestion = !loading && !question && !learning?.practice_completion
  // Gợi ý 3 mức: lấy sẵn từ instant_check (mở ngay khi em sai); không có thì lấy từ tin nhắn
  // Tí Bot có metadata đúng câu + đúng mức.
  const hintLevel = Math.max(learning?.hint_level ?? 0, Math.min(3, wrongCount))
  const hintTexts: Record<number, string> = {}
  for (const message of tutor.messages) {
    const meta = message.tutor?.metadata as { session_exercise_id?: string; hint_level?: number } | undefined
    const action = (message.tutor?.response as { pedagogical_action?: string } | undefined)?.pedagogical_action
    if (message.role === 'assistant' && action === 'provide_hint' && meta?.session_exercise_id === sessionId && meta?.hint_level) {
      hintTexts[meta.hint_level] = message.content
    }
  }
  learning?.instant_check?.hints.forEach((text, index) => { hintTexts[index + 1] = text })
  const hasQuestion = !!question && !!learning?.current_question
  const HINT_LEVELS = [
    { level: 1, name: 'Quan sát' },
    { level: 2, name: 'Nghĩ thử' },
    { level: 3, name: 'Gợi mở' },
  ]
  const useStatuses = statuses.length > 0

  const primary = 'inline-flex min-h-[56px] items-center gap-2 rounded-2xl bg-[#2465DE] px-7 text-lg font-extrabold text-white transition hover:bg-[#1954C5] disabled:cursor-not-allowed disabled:opacity-50'
  const secondary = 'inline-flex min-h-[56px] items-center gap-2 rounded-2xl border border-[#D8E5F7] bg-white px-6 text-lg font-extrabold text-[#2465DE] transition hover:bg-[#EAF2FF] disabled:cursor-not-allowed disabled:opacity-50'

  return (
    <div className="mx-auto max-w-[1440px] px-5 pb-8 pt-6 sm:px-8 lg:px-12">

      {(tutor.error || tutor.notice || !lessonId) && (
        <section className="mb-5 space-y-2">
          {!lessonId && <p role="alert" className="rounded-xl bg-amber-50 p-3 text-sm font-semibold text-amber-800">Thiếu mã bài học. Hãy quay lại danh sách bài và chọn lại bài.</p>}
          {tutor.error && <div role="alert" className="rounded-xl bg-red-50 p-3 text-sm font-semibold text-red-700">{tutor.error}<button type="button" onClick={retryPending} className="ml-3 underline">Thử lại</button></div>}
          {tutor.notice && <div role="status" className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800"><p>{tutor.notice}</p><button type="button" onClick={retryPending} className="mt-2 font-bold underline">Tiếp tục</button></div>}
        </section>
      )}

      <div>
      <div className="min-w-0 space-y-5">
      {useStatuses && !loading && (
        <nav aria-label="Chọn câu hỏi" className="flex flex-wrap items-center gap-2 rounded-[22px] border border-[#D8E5F7] bg-white p-3 shadow-[0_5px_18px_rgba(30,65,115,0.05)] sm:px-5">
          {statuses.map((item) => {
            const style = STATUS_STYLE[item.status]
            const active = item.session_exercise_id === navTarget
            return (
              <button key={item.session_exercise_id} type="button" onClick={() => goTo(item.session_exercise_id)} disabled={finishing}
                aria-current={active ? 'step' : undefined} aria-label={`Câu ${item.sequence_no}, ${style.label}`}
                className={`flex h-12 w-12 items-center justify-center rounded-2xl border-2 text-lg font-black transition hover:-translate-y-0.5 disabled:cursor-not-allowed ${style.cls} ${active ? 'ring-4 ring-[#2465DE]/40 ring-offset-1' : ''}`}>
                {isDone(item.status) ? '✓' : item.sequence_no}
              </button>
            )
          })}
          <span className="ml-auto text-base font-extrabold text-[#5A7192]">✅ Đã xong {statuses.length - unfinished}/{statuses.length} câu</span>
        </nav>
      )}

      <section className="min-w-0 rounded-[26px] border border-[#D8E5F7] bg-white p-5 shadow-[0_5px_18px_rgba(30,65,115,0.05)] sm:p-8">
        {loading && (
          <div aria-busy="true" aria-label="Đang chuẩn bị câu hỏi">
            <div className="h-8 w-28 animate-pulse rounded-full bg-[#F1F5FC]" />
            <div className="mt-4 h-9 w-3/4 animate-pulse rounded-xl bg-[#F1F5FC]" />
            <div className="mt-6 grid gap-3 sm:grid-cols-2">{Array.from({ length: 4 }, (_, i) => <div key={i} className="h-16 animate-pulse rounded-2xl bg-[#F1F5FC]" />)}</div>
            <p className="mt-5 text-center font-semibold text-[#5A7192]">Tí Bot đang chuẩn bị câu hỏi…</p>
          </div>
        )}

        {noQuestion && (
          <div className="flex min-h-[300px] flex-col items-center justify-center rounded-[22px] border border-dashed border-[#D8E5F7] bg-[#F7FAFF] px-6 py-10 text-center">
            <p className="text-5xl" aria-hidden="true">✏️</p>
            <p className="mt-4 text-xl font-black text-[#193456]">Chưa có câu hỏi luyện tập</p>
            <p className="mt-2 max-w-md font-semibold text-[#5A7192]">Bài này chưa có câu hỏi, hoặc hệ thống đang tạm gián đoạn. Em quay lại sau nhé!</p>
            <button type="button" onClick={() => navigate(paths.lesson(lessonId))} className="mt-6 rounded-2xl border border-[#D8E5F7] bg-white px-5 py-3 font-extrabold text-[#2465DE] transition hover:bg-[#EAF2FF]">
              Xem lại kiến thức
            </button>
          </div>
        )}

        {!loading && (learning?.practice_completion || learning?.phase === 'completed') && (
          <div className="flex min-h-[260px] flex-col items-center justify-center text-center">
            <p className="text-6xl" aria-hidden="true">🏆</p>
            <p className="mt-4 text-2xl font-black text-[#193456]">Em đã làm xong bài luyện tập!</p>
            <p className="mt-2 font-semibold text-[#5A7192]">Tí Bot đang mở trang kết quả cho em…</p>
          </div>
        )}

        {!loading && navigating && learning?.phase !== 'completed' && (
          <div role="status" className="flex min-h-[260px] flex-col items-center justify-center gap-4 text-center">
            <span className="h-10 w-10 animate-spin rounded-full border-4 border-[#2465DE] border-t-transparent" aria-hidden="true" />
            <p className="text-xl font-black text-[#193456]">{finishing ? 'Đang nộp bài…' : `Đang mở câu ${targetNo}…`}</p>
          </div>
        )}

        {question && learning?.current_question && !navigating && learning.phase !== 'completed' && (
          <>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="inline-flex rounded-full bg-[#EAF2FF] px-4 py-2 text-base font-black text-[#2465DE]">Câu {questionNo}</span>
              {!useStatuses && <span className="text-base font-extrabold text-[#5A7192]">✅ Đã xong {learning.completed_count} câu</span>}
            </div>
            <section aria-label="Đề bài" className="mt-4 [&_p]:text-2xl [&_p]:font-black [&_p]:leading-snug sm:[&_p]:text-[28px]">
              <LessonContent content={question.title} />
            </section>

            <div className="mt-6 text-lg">
              <ExerciseQuestionRenderer question={question} value={answer} onChange={chooseAnswer}
                disabled={resolved || serverChecking || (!instant && !tutor.state?.can_send)} />
            </div>

            {serverChecking ? (
              <p role="status" className="mt-6 flex items-center gap-3 rounded-2xl bg-[#EAF2FF] p-4 text-lg font-extrabold text-[#2465DE]">
                <span className="h-5 w-5 shrink-0 animate-spin rounded-full border-[3px] border-[#2465DE] border-t-transparent" aria-hidden="true" />
                Đang kiểm tra câu trả lời của em…
              </p>
            ) : hasResult && (
              <p role="status" className={`mt-6 flex items-center gap-3 rounded-2xl p-4 text-lg font-extrabold ${lastCorrect ? 'bg-[#E7F5ED] text-[#24734B]' : 'bg-[#FFF5DC] text-[#9A6B00]'}`}>
                <span className="text-2xl" aria-hidden="true">{lastCorrect ? '🎉' : '🤔'}</span>
                {lastCorrect ? 'Chính xác! Em giỏi lắm!' : 'Chưa đúng rồi, em thử suy nghĩ thêm nhé. Xem gợi ý bên dưới rồi chọn lại.'}
              </p>
            )}

            {learning.solution_display && (
              <div className="mt-5 rounded-2xl border border-[#BFE5CF] bg-[#E7F5ED] p-5">
                <p className="text-sm font-extrabold uppercase tracking-wider text-[#24734B]">Đáp án</p>
                <p className="mt-1 text-lg font-black text-[#193456]">{learning.solution_display.answer_text}</p>
                <p className="mt-2 text-base leading-7 text-[#3D5A47]">{learning.solution_display.explanation}</p>
              </div>
            )}

            <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-[#E7EEF8] pt-6">
              {useStatuses ? (
                <button type="button" onClick={() => (unfinished > 0 ? setConfirmFinish(true) : enqueue({ kind: 'finish' }))} className={secondary}>
                  <span aria-hidden="true">📤</span> Nộp bài
                </button>
              ) : <span />}
              <div className="flex flex-wrap gap-3 sm:justify-end">
                {!instantSubmit && !resolved && <button type="button" onClick={() => submit()} disabled={serverChecking || (!instant && !tutor.state?.can_send) || !toBackendAnswer(learning.current_question, answer ?? '')} className={primary}>{serverChecking ? 'Đang kiểm tra…' : 'Gửi câu trả lời'}</button>}
                {useStatuses
                  ? nextTarget && <button type="button" onClick={() => goTo(nextTarget.session_exercise_id)} className={resolved ? primary : secondary}>Câu tiếp theo <span aria-hidden="true">→</span></button>
                  : allowed('next') && <button type="button" onClick={() => void tutor.act('next', { session_exercise_id: sessionId! })} className={primary}>Câu tiếp theo <span aria-hidden="true">→</span></button>}
              </div>
            </div>
          </>
        )}
      </section>

      {!loading && (
        <section className="rounded-[26px] border border-[#F3D48A] bg-[#FFFBF0] p-5 shadow-[0_5px_18px_rgba(30,65,115,0.05)] sm:p-6" aria-label="Gợi ý">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-[auto_repeat(3,minmax(0,1fr))] md:items-stretch">
            <p className="flex items-center gap-2 text-lg font-black text-[#9A6B00] md:pr-2">
              <span className="text-2xl" aria-hidden="true">💡</span>Gợi ý:
            </p>
            {HINT_LEVELS.map(({ level, name }) => {
              const text = hintTexts[level]
              const opened = hintLevel >= level
              return (
                <div key={level} className={`flex flex-col rounded-2xl p-4 ${opened ? 'bg-white shadow-[0_2px_6px_rgba(154,107,0,0.08)]' : 'border border-dashed border-[#F3D48A] bg-transparent'}`}>
                  <p className="flex items-center gap-2 text-sm font-extrabold text-[#9A6B00]">
                    <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs ${opened ? 'bg-[#FFC957] text-[#8A4B00]' : 'bg-[#F6E7BF] text-[#9A6B00]'}`}>{level}</span>
                    Mức {level} · {name}
                  </p>
                  {!hasQuestion || navigating ? (
                    <p className="mt-2 text-sm font-semibold text-[#B49A5E]">Chưa có gợi ý</p>
                  ) : opened ? (
                    <p className="mt-2 text-base font-semibold leading-6 text-[#193456]">{text ?? (learning?.instant_check ? 'Câu này chưa có gợi ý cho mức này.' : 'Tí Bot đang chuẩn bị lời gợi ý…')}</p>
                  ) : (
                    <p className="mt-2 text-sm font-semibold text-[#B49A5E]">🔒 Mở khi em trả lời sai lần {level}</p>
                  )}
                </div>
              )
            })}
          </div>
        </section>
      )}
      </div>
      </div>

      {confirmFinish && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0F2340]/40 p-4" onClick={() => setConfirmFinish(false)}>
          <div role="dialog" aria-modal="true" aria-label="Nộp bài" onClick={(event) => event.stopPropagation()} className="w-full max-w-md rounded-3xl bg-white p-6 text-center shadow-2xl sm:p-8">
            <p className="text-5xl" aria-hidden="true">📤</p>
            <p className="mt-3 text-2xl font-black text-[#193456]">Em muốn nộp bài?</p>
            <p className="mt-2 text-lg font-semibold text-[#5A7192]">Em còn <b className="text-[#9A6B00]">{unfinished} câu</b> chưa làm xong. Câu chưa xong sẽ tính là chưa đạt. Em có chắc muốn nộp bài không?</p>
            <div className="mt-6 flex flex-col gap-3 sm:flex-row sm:justify-center">
              <button type="button" autoFocus onClick={() => setConfirmFinish(false)} className={secondary}>Làm tiếp</button>
              <button type="button" onClick={() => { setConfirmFinish(false); enqueue({ kind: 'finish' }) }} className={primary}>Nộp bài</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
