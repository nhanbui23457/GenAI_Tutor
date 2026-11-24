import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import ExerciseQuestionRenderer from '../components/exercises/ExerciseQuestionRenderer'
import type { ExerciseAnswer, ExerciseQuestion } from '../components/exercises/types'
import type { TutorAnswer, TutorQuestion } from '../lib/api'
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
  const { exerciseId } = useParams()
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const lessonId = searchParams.get('lesson_id') ?? ''
  const tutor = useTutorSession('practice', lessonId, 'Luyện tập: Các bộ phận máy tính', searchParams.get('session_id') ?? undefined)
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
  const assistantReply = [...tutor.messages].reverse().find((message) => message.role === 'assistant')
  const assistantMessage = assistantReply?.content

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
      navigate(`/lessons/computer-parts/exercises/${exerciseId ?? 'practice'}/result?session=${encodeURIComponent(tutor.state.session_id)}&lesson_id=${encodeURIComponent(lessonId)}`, {
        replace: true,
        state: { backendSummary: learning.summary, completedCount: learning.completed_count },
      })
    }
  }, [exerciseId, learning, lessonId, navigate, tutor.state])

  const retryPending = () => void tutor.retry()
  const submit = () => {
    if (!question || !learning?.current_session_exercise_id) return
    const studentAnswer = toBackendAnswer(learning.current_question!, answer ?? '')
    if (!studentAnswer) return
    void tutor.act('submit_answer', { session_exercise_id: learning.current_session_exercise_id, student_answer: studentAnswer })
  }

  return (
    <div className="min-h-screen bg-[#F5F8FF] px-4 py-8">
      <div className="mx-auto max-w-3xl">
        <button onClick={() => navigate(`/lessons/computer-parts/exercises${lessonId ? `?lesson_id=${encodeURIComponent(lessonId)}` : ''}`)} className="mb-6 text-sm font-semibold text-[#5A7192] hover:text-[#2465DE]">← Danh sách bài tập</button>
        {tutor.error && <div role="alert" className="mb-5 rounded-2xl border border-red-200 bg-red-50 p-5 text-sm font-semibold text-red-800">{tutor.error}{' '}<button onClick={retryPending} className="ml-2 underline">Thử lại</button></div>}
        {tutor.notice && <div role="status" className="mb-5 rounded-2xl bg-amber-50 p-4 text-sm text-amber-800"><p>{tutor.notice}</p><button onClick={retryPending} className="mt-2 font-bold underline">Tiếp tục</button></div>}
        {tutor.busy && !tutor.state && <p role="status" className="rounded-2xl bg-white p-6 text-center text-[#5A7192]">Đang tạo phiên luyện tập…</p>}
        {!lessonId && <p role="alert" className="rounded-2xl bg-amber-50 p-5 text-amber-800">Thiếu lesson UUID từ danh mục Backend. Quay lại bài học và chọn đúng bài trong danh mục.</p>}
        {learning && (
          <>
            <section className="mb-5 rounded-2xl border border-[#D8E5F7] bg-white p-5">
              <div className="flex items-center justify-between gap-3">
                <div><p className="font-bold text-[#2465DE]">Luyện tập theo kế hoạch Backend</p><p className="mt-1 text-sm text-[#5A7192]">Câu {learning.current_sequence_no ?? learning.completed_count}/{learning.practice_completion ? learning.completed_count : 8}</p></div>
                <span className="rounded-full bg-[#EAF2FF] px-3 py-2 text-sm font-bold text-[#2465DE]">{learning.completed_count}/8</span>
              </div>
              <div className="mt-4 h-2 overflow-hidden rounded-full bg-[#EAF2FF]"><div className="h-full bg-[#2465DE] transition-all" style={{ width: `${Math.min(100, (learning.completed_count / 8) * 100)}%` }} /></div>
            </section>
            {question && learning.current_question && (
              <section className="rounded-2xl border border-[#D8E5F7] bg-white p-6 shadow-sm">
                <p className="mb-2 text-sm font-semibold text-[#2465DE]">Câu hỏi từ Backend</p>
                <h1 className="mb-5 text-xl font-bold text-[#193456]">{question.title}</h1>
                <ExerciseQuestionRenderer question={question} value={answer} onChange={setAnswer} disabled={!allowed('submit_answer')} />
                {assistantMessage && <div className="mt-5 rounded-xl bg-[#EAF2FF] p-4 leading-6 text-[#193456]">{assistantReply?.is_demo && <p className="mb-1 text-xs font-extrabold text-amber-800">Phản hồi thử nghiệm</p>}<p aria-live="polite">{assistantMessage}</p></div>}
                {learning.last_attempt && <p className={`mt-4 rounded-xl p-4 text-sm font-bold ${learning.last_attempt.is_correct ? 'bg-green-50 text-green-800' : 'bg-amber-50 text-amber-800'}`}>{learning.last_attempt.is_correct ? 'Chính xác!' : 'Chưa đúng, em thử suy nghĩ thêm nhé.'}</p>}
                {learning.solution_display && <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 p-4"><p className="font-bold text-emerald-900">{learning.solution_display.answer_text}</p><p className="mt-2 text-sm leading-6 text-emerald-800">{learning.solution_display.explanation}</p></div>}
                <div className="mt-6 flex flex-wrap gap-3">
                  {learning.question_phase === 'awaiting_answer' && <button onClick={submit} disabled={!allowed('submit_answer') || !toBackendAnswer(learning.current_question, answer ?? '')} className="rounded-xl bg-[#2465DE] px-5 py-3 font-semibold text-white disabled:opacity-50">Gửi câu trả lời</button>}
                  {allowed('retry_answer') && <button onClick={() => void tutor.act('retry_answer', { session_exercise_id: learning.current_session_exercise_id! })} className="rounded-xl bg-[#2465DE] px-5 py-3 font-semibold text-white">Thử lại</button>}
                  {allowed('request_hint') && <button onClick={() => void tutor.act('request_hint', { session_exercise_id: learning.current_session_exercise_id! })} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-semibold text-[#2465DE]">Gợi ý</button>}
                  {allowed('rephrase') && learning.last_hint_message_id && <button onClick={() => void tutor.act('rephrase', { session_exercise_id: learning.current_session_exercise_id!, source_message_id: learning.last_hint_message_id! })} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-semibold text-[#2465DE]">Giải thích cách khác</button>}
                  {allowed('reveal_answer') && <button onClick={() => void tutor.act('reveal_answer', { session_exercise_id: learning.current_session_exercise_id! })} className="rounded-xl border border-amber-300 px-5 py-3 font-semibold text-amber-800">Xem đáp án</button>}
                  {allowed('next') && <button onClick={() => void tutor.act('next', { session_exercise_id: learning.current_session_exercise_id! })} className="rounded-xl bg-[#2465DE] px-5 py-3 font-semibold text-white">Câu tiếp theo</button>}
                </div>
              </section>
            )}
          </>
        )}
      </div>
    </div>
  )
}
