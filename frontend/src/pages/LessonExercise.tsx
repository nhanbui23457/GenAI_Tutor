import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import ExerciseQuestionRenderer from '../components/exercises/ExerciseQuestionRenderer'
import LessonContent from '../components/LessonContent'
import type { ExerciseAnswer, ExerciseQuestion } from '../components/exercises/types'
import type { TutorAnswer, TutorQuestion } from '../lib/api'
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
  const setAnswer = (value: ExerciseAnswer) => setAnswerState({ exerciseId: currentExerciseId, value })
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
        state: { backendSummary: learning.summary, completedCount: learning.completed_count },
      })
    }
  }, [learning, lessonId, navigate, tutor.state])

  const retryPending = () => void tutor.retry()
  const submit = (value: ExerciseAnswer | undefined = answer) => {
    if (!question || !learning?.current_session_exercise_id) return
    const studentAnswer = toBackendAnswer(learning.current_question!, value ?? '')
    if (!studentAnswer) return
    void tutor.act('submit_answer', { session_exercise_id: learning.current_session_exercise_id, student_answer: studentAnswer })
  }
  // Câu một lựa chọn / đúng–sai / chọn hình: chọn là nộp luôn. Nối cặp, sắp xếp, điền chữ
  // vẫn cần nút gửi vì em phải làm xong cả câu mới nộp được.
  const instantSubmit = !!learning?.current_question && ['single_choice', 'boolean'].includes(learning.current_question.response_mode)
  const chooseAnswer = (value: ExerciseAnswer) => {
    setAnswer(value)
    if (instantSubmit && allowed('submit_answer')) submit(value)
  }

  // Gợi ý tự mở theo số lần sai: mức 1 mở sẵn, sai lần 1 mở mức 2, sai lần 2 mở mức 3.
  // Sau mỗi lần sai, tự cho em chọn lại (retry_answer).
  const autoActing = useRef(false)
  useEffect(() => {
    const exerciseId = learning?.current_session_exercise_id
    if (!learning?.current_question || !exerciseId || autoActing.current || !tutor.state?.can_send || tutor.busy) return
    if (learning.question_phase?.startsWith('resolved_')) return
    const wrong = Math.max(0, learning.attempt_no - (learning.last_attempt?.is_correct ? 1 : 0))
    const wantedLevel = Math.min(3, 1 + wrong)
    const actions = tutor.state.allowed_actions
    const action = learning.hint_level < wantedLevel && actions.includes('request_hint')
      ? 'request_hint'
      : actions.includes('retry_answer') ? 'retry_answer' : null
    if (!action) return
    autoActing.current = true
    void act(action, { session_exercise_id: exerciseId }).finally(() => { autoActing.current = false })
  }, [act, learning, tutor.busy, tutor.state])

  const sessionId = learning?.current_session_exercise_id ?? undefined
  const questionNo = learning ? learning.current_sequence_no ?? learning.completed_count + 1 : null
  // Đang tải bài học, hoặc phiên luyện tập chưa sẵn sàng mà cũng chưa báo lỗi.
  const loading = lessonLoading || (!!lesson && !tutor.state && !tutor.error)
  const noQuestion = !loading && !question && !learning?.practice_completion
  // Gợi ý 3 mức của câu đang làm (Backend chỉ mở mức kế tiếp). Lời gợi ý mỗi mức lấy từ
  // tin nhắn Tí Bot có metadata đúng câu + đúng mức; "giải thích cách khác" thay lời cũ.
  const hintLevel = learning?.hint_level ?? 0
  const hintTexts: Record<number, string> = {}
  for (const message of tutor.messages) {
    const meta = message.tutor?.metadata as { session_exercise_id?: string; hint_level?: number } | undefined
    const action = (message.tutor?.response as { pedagogical_action?: string } | undefined)?.pedagogical_action
    if (message.role === 'assistant' && action === 'provide_hint' && meta?.session_exercise_id === sessionId && meta?.hint_level) {
      hintTexts[meta.hint_level] = message.content
    }
  }
  const hasQuestion = !!question && !!learning?.current_question
  const HINT_LEVELS = [
    { level: 1, name: 'Quan sát' },
    { level: 2, name: 'Nghĩ thử' },
    { level: 3, name: 'Gợi mở' },
  ]

  const primary = 'inline-flex min-h-[56px] items-center gap-2 rounded-2xl bg-[#2465DE] px-7 text-lg font-extrabold text-white transition hover:bg-[#1954C5] disabled:cursor-not-allowed disabled:opacity-50'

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

        {!loading && learning?.practice_completion && !question && (
          <div className="flex min-h-[260px] flex-col items-center justify-center text-center">
            <p className="text-6xl" aria-hidden="true">🏆</p>
            <p className="mt-4 text-2xl font-black text-[#193456]">Em đã làm xong bài luyện tập!</p>
            <p className="mt-2 font-semibold text-[#5A7192]">Tí Bot đang mở trang kết quả cho em…</p>
          </div>
        )}

        {question && learning?.current_question && (
          <>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="inline-flex rounded-full bg-[#EAF2FF] px-4 py-2 text-base font-black text-[#2465DE]">Câu {questionNo}</span>
              <span className="text-base font-extrabold text-[#5A7192]">✅ Đã xong {learning.completed_count} câu</span>
            </div>
            <section aria-label="Đề bài" className="mt-4 [&_p]:text-2xl [&_p]:font-black [&_p]:leading-snug sm:[&_p]:text-[28px]">
              <LessonContent content={question.title} />
            </section>

            <div className="mt-6 text-lg">
              <ExerciseQuestionRenderer question={question} value={answer} onChange={chooseAnswer} disabled={!allowed("submit_answer")} />
            </div>

            {learning.last_attempt && (
              <p className={`mt-6 flex items-center gap-3 rounded-2xl p-4 text-lg font-extrabold ${learning.last_attempt.is_correct ? 'bg-[#E7F5ED] text-[#24734B]' : 'bg-[#FFF5DC] text-[#9A6B00]'}`}>
                <span className="text-2xl" aria-hidden="true">{learning.last_attempt.is_correct ? '🎉' : '🤔'}</span>
                {learning.last_attempt.is_correct ? 'Chính xác! Em giỏi lắm!' : 'Chưa đúng rồi, em thử suy nghĩ thêm nhé.'}
              </p>
            )}

            {learning.solution_display && (
              <div className="mt-5 rounded-2xl border border-[#BFE5CF] bg-[#E7F5ED] p-5">
                <p className="text-sm font-extrabold uppercase tracking-wider text-[#24734B]">Đáp án</p>
                <p className="mt-1 text-lg font-black text-[#193456]">{learning.solution_display.answer_text}</p>
                <p className="mt-2 text-base leading-7 text-[#3D5A47]">{learning.solution_display.explanation}</p>
              </div>
            )}

            <div className="mt-8 flex flex-wrap justify-end gap-3 border-t border-[#E7EEF8] pt-6">
              <div className="flex flex-wrap gap-3 sm:justify-end">
                {!instantSubmit && learning.question_phase === 'awaiting_answer' && <button type="button" onClick={() => submit()} disabled={!allowed('submit_answer') || !toBackendAnswer(learning.current_question, answer ?? '')} className={primary}>Gửi câu trả lời</button>}
                {allowed('next') && <button type="button" onClick={() => void tutor.act('next', { session_exercise_id: sessionId! })} className={primary}>Câu tiếp theo <span aria-hidden="true">→</span></button>}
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
                  {!hasQuestion ? (
                    <p className="mt-2 text-sm font-semibold text-[#B49A5E]">Chưa có gợi ý</p>
                  ) : opened ? (
                    <p className="mt-2 text-base font-semibold leading-6 text-[#193456]">{text ?? 'Tí Bot đang chuẩn bị lời gợi ý…'}</p>
                  ) : (
                    <p className="mt-2 text-sm font-semibold text-[#B49A5E]">🔒 Mở khi em trả lời sai lần {level - 1}</p>
                  )}
                </div>
              )
            })}
          </div>
        </section>
      )}
      </div>
      </div>
    </div>
  )
}
