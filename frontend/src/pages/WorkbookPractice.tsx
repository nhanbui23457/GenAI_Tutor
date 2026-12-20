import { useEffect, useRef, useState, type SetStateAction } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import MarkdownMessage from '../components/ai/MarkdownMessage'
import { api, ApiError, errorMessage, type WorkbookAiReview, type WorkbookEvent, type WorkbookLessonSubmit, type WorkbookQuestion } from '../lib/api'
import { paths } from '../lib/routes'
import { lessonLabel, useLesson } from '../lib/useLesson'

/*
 * Luyện vở bài tập (GET /workbook/lessons/:grade/:series/:code).
 * Bài làm lưu theo tài khoản; câu chọn đáp án / sắp xếp / điền được chấm theo lời giải
 * nguồn. Câu tự luận: nộp cả bài xong, Tí Bot (AI) lần lượt chấm từng câu bằng cách so bài làm
 * với lời giải (POST /workbook/questions/:id/ai-grade), cho điểm 0–10 và nhận xét.
 * Dựa trên trang WorkbookPractice của nhánh dev (commit b80dd22), làm lại theo giao diện hiện tại.
 */

const primary = 'rounded-xl bg-[#2465DE] px-5 py-3 font-extrabold text-white transition hover:bg-[#1954C5] disabled:cursor-not-allowed disabled:opacity-50'
const option = 'flex cursor-pointer items-start gap-3 rounded-2xl border-2 border-[#E0EAF8] bg-white p-3.5 transition hover:border-[#B9CEED] has-[:checked]:border-[#2465DE] has-[:checked]:bg-[#EAF2FF]'
const imageSrc = (url: string) => (url.startsWith('/api/v1/') ? api.workbookImage(url) : url)
const optionImage = (option: WorkbookQuestion['options'][number]) => option.image_url ?? (/^(https?:\/\/|\/api\/v1\/)\S+$/i.test(option.text) ? option.text : null)

const MODE_HINT: Record<WorkbookQuestion['response_mode'], string> = {
  single_choice: 'Chọn một ý đúng',
  multiple_choice: 'Chọn tất cả ý đúng',
  ordering: 'Sắp xếp các bước bằng nút ↑ ↓',
  matching: 'Chọn mục tương ứng cho từng ý',
  fill: 'Điền câu trả lời ngắn vào từng ô',
  written: 'Viết câu trả lời của em',
}

type DraftAnswer = { selected: string[]; text: string }
/** Trạng thái Tí Bot chấm một câu tự luận ở trình duyệt. */
type AiGrading = { state: 'pending' } | { state: 'error'; message: string }

const VERDICT: Record<WorkbookAiReview['verdict'], { label: string; box: string; text: string }> = {
  correct: { label: 'Đúng rồi, em giỏi lắm!', box: 'bg-emerald-50', text: 'text-emerald-700' },
  partially_correct: { label: 'Em đúng một phần.', box: 'bg-amber-50', text: 'text-amber-700' },
  incorrect: { label: 'Chưa đúng.', box: 'bg-amber-50', text: 'text-amber-700' },
}

/** Câu tự luận đã nộp, chưa được Tí Bot chấm. */
const needsAiGrade = (question: WorkbookQuestion) =>
  question.response_mode === 'written' && question.progress.attempts > 0 && question.progress.is_correct === null && !question.progress.ai_review

function initialAnswer(question: WorkbookQuestion): DraftAnswer {
  return question.progress.last_answer ?? {
    selected: question.response_mode === 'ordering' ? question.options.map((option) => option.id) : [],
    text: '',
  }
}

function answerReady(question: WorkbookQuestion, answer: DraftAnswer | undefined): boolean {
  if (question.progress.attempts > 0) return true
  if (!answer) return false
  if (question.response_mode === 'written') return !!answer.text.trim()
  const groups = [...new Set(question.options.flatMap((option) => option.group ? [option.group] : []))]
  const completeGroups = groups.every((group) => answer.selected.some((id) => question.options.some((option) => option.id === id && option.group === group)))
  const completeFields = question.response_mode !== 'fill' || question.options.every((option) =>
    answer.selected.some((value) => value.startsWith(`${option.id}:`) && !!value.slice(option.id.length + 1).trim()))
  return answer.selected.length > 0 && completeGroups && completeFields
}

function Question({ question, number, answer, onAnswer, submitted, submitting, onUpdate, ai, onRetryAi }: {
  question: WorkbookQuestion; number: number; answer: DraftAnswer
  onAnswer: (answer: DraftAnswer) => void; submitted: boolean; submitting: boolean
  onUpdate: (question: WorkbookQuestion) => void
  ai?: AiGrading; onRetryAi: () => void
}) {
  const p = question.progress
  const { selected, text } = answer
  const setSelected = (next: SetStateAction<string[]>) => onAnswer({ ...answer, selected: typeof next === 'function' ? next(selected) : next })
  const setText = (next: string) => onAnswer({ ...answer, text: next })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [uncertain, setUncertain] = useState(false)
  // Giữ nguyên sự kiện khi gửi lại sau lỗi mạng, để máy chủ nhận ra là cùng một lần nộp.
  const pending = useRef<WorkbookEvent | null>(null)
  const locked = useRef(false)

  const groups = [...new Set(question.options.flatMap((o) => (o.group ? [o.group] : [])))]
  const inGroup = (id: string, group: string) => question.options.some((o) => o.id === id && o.group === group)
  const fillValue = (id: string) => selected.find((value) => value.startsWith(`${id}:`))?.slice(id.length + 1) ?? ''
  const disabled = busy || uncertain || submitting || submitted || p.attempts > 0

  async function reveal() {
    if (locked.current) return
    locked.current = true
    setBusy(true)
    setError('')
    const event = pending.current ?? {
      event_id: crypto.randomUUID(), revision: question.revision, expected_version: p.version, action: 'reveal' as const,
    }
    pending.current = event
    try {
      const result = await api.workbookEvent(question.id, event)
      pending.current = null
      setUncertain(false)
      onUpdate({ ...question, progress: result.progress })
    } catch (cause) {
      setError(errorMessage(cause))
      const mayHaveSaved = cause instanceof ApiError && cause.uncertain
      setUncertain(mayHaveSaved)
      if (!mayHaveSaved) pending.current = null
    } finally {
      locked.current = false
      setBusy(false)
    }
  }

  return (
    <article className="rounded-[26px] border border-[#D8E5F7] bg-white p-5 shadow-[0_5px_18px_rgba(30,65,115,0.05)] sm:p-6">
      <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#EAF2FF] text-lg font-black text-[#2465DE]">{number}</span>

      {question.source_note && <p className="mt-4 rounded-2xl bg-amber-50 p-3 text-sm font-semibold text-amber-900">{question.source_note}</p>}

      {!!p.previous_submissions?.length && (
        <details className="mt-4 rounded-2xl bg-amber-50 p-4 text-sm">
          <summary className="cursor-pointer font-extrabold text-amber-900">Bài làm ở phiên bản trước ({p.previous_submissions.length})</summary>
          <p className="mt-2 text-amber-900">Đề hoặc cách chấm đã được cập nhật. Bài làm cũ vẫn được giữ; em làm lại để có kết quả theo đề mới.</p>
          {p.previous_submissions.map((saved, index) => (
            <p key={`${saved.revision}:${index}`} className="mt-2 whitespace-pre-wrap border-t border-amber-200 pt-2">
              {saved.last_answer?.text || (saved.last_answer?.selected.length ? `Các ý đã chọn: ${saved.last_answer.selected.join(', ')}` : 'Chưa có câu trả lời.')}
            </p>
          ))}
        </details>
      )}

      {question.context.map((context, index) => (
        <aside key={index} className="mt-4 rounded-2xl bg-[#EAF2FF] p-4">
          <p className="mb-1 font-extrabold text-[#2465DE]">📖 {context.title || 'Thông tin cho câu hỏi'}</p>
          <MarkdownMessage content={context.content} />
        </aside>
      ))}

      <div className="mt-4 text-base text-[#193456]"><MarkdownMessage content={question.prompt} /></div>

      {question.images.map((url, index) => (
        <img
          key={url} src={imageSrc(url)} alt={`Hình câu hỏi ${index + 1}`}
          className="mt-4 h-auto max-w-full rounded-2xl border border-[#E0EAF8]"
          onError={() => setError('Chưa tải được hình của câu hỏi. Em vẫn có thể làm bài; hãy tải lại trang nếu cần xem hình.')}
        />
      ))}

      <div className="mt-5">
        <fieldset disabled={disabled} className="space-y-3">
          <legend className="mb-3 font-extrabold text-[#526987]">✏️ {groups.length && question.response_mode !== 'matching' ? 'Chọn một phương án cho từng ý' : MODE_HINT[question.response_mode]}</legend>

          {question.response_mode === 'written' && <>
            <textarea aria-label="Bài làm của em" value={text} onChange={(e) => setText(e.target.value)} maxLength={6000} rows={5} className="w-full rounded-2xl border-2 border-[#E0EAF8] p-3.5 text-base outline-none focus:border-[#2465DE]" />
            <p className="text-sm text-[#5A7192]">Sau khi em nộp cả bài, Tí Bot sẽ đọc câu trả lời, so với lời giải và chấm điểm câu này.</p>
          </>}

          {question.response_mode === 'fill' && question.options.map((o) => (
            <label key={o.id} className="block space-y-2 rounded-2xl border-2 border-[#E0EAF8] p-3.5">
              <span className="block font-bold text-[#193456]">{o.text}</span>
              <input
                aria-label={o.text} maxLength={200} autoComplete="off" value={fillValue(o.id)}
                onChange={(e) => setSelected((prev) => [...prev.filter((v) => !v.startsWith(`${o.id}:`)), `${o.id}:${e.target.value}`])}
                className="w-full rounded-xl border border-[#D8E5F7] p-3 outline-none focus:border-[#2465DE]"
              />
            </label>
          ))}

          {question.response_mode === 'ordering' && (
            <ol className="space-y-2">
              {selected.map((id, index) => (
                <li key={id} className="flex items-center gap-2 rounded-2xl border-2 border-[#E0EAF8] p-3">
                  <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-sky-50 font-black text-sky-700">{index + 1}</span>
                  <span className="flex-1 font-semibold text-[#193456]">{question.options.find((o) => o.id === id)?.text}</span>
                  {[-1, 1].map((delta) => (
                    <button
                      key={delta} type="button" aria-label={delta < 0 ? 'Đưa lên' : 'Đưa xuống'}
                      disabled={disabled || index + delta < 0 || index + delta >= selected.length}
                      onClick={() => { const copy = [...selected]; [copy[index], copy[index + delta]] = [copy[index + delta], copy[index]]; setSelected(copy) }}
                      className="h-9 w-9 rounded-lg border border-[#D8E5F7] font-bold text-[#526987] hover:bg-[#F4F8FF] disabled:opacity-30"
                    >
                      {delta < 0 ? '↑' : '↓'}
                    </button>
                  ))}
                </li>
              ))}
            </ol>
          )}

          {question.response_mode === 'matching' && groups.map((group) => (
            <label key={group} className="block space-y-2 rounded-2xl border-2 border-[#E0EAF8] p-3.5">
              <span className="block font-bold text-[#193456]">{group}</span>
              <select
                aria-label={group} value={selected.find((id) => inGroup(id, group)) ?? ''}
                onChange={(e) => setSelected((prev) => [...prev.filter((id) => !inGroup(id, group)), ...(e.target.value ? [e.target.value] : [])])}
                className="w-full rounded-xl border border-[#D8E5F7] bg-white p-3 outline-none focus:border-[#2465DE]"
              >
                <option value="">Chọn mục tương ứng…</option>
                {question.options.filter((o) => o.group === group).map((o) => <option key={o.id} value={o.id}>{o.text}</option>)}
              </select>
            </label>
          ))}

          {(question.response_mode === 'single_choice' || question.response_mode === 'multiple_choice') && (groups.length > 0
            ? groups.map((group) => (
              <fieldset key={group} className="rounded-2xl border-2 border-[#E0EAF8] p-3.5">
                <legend className="px-1 font-bold text-[#193456]">{group}</legend>
                <div className="grid gap-2 lg:grid-cols-2">{question.options.filter((o) => o.group === group).map((o) => (
                  <label key={o.id} className={option}>
                    <input type="radio" className="mt-1" name={`answer-${question.id}-${group}`} checked={selected.includes(o.id)}
                      onChange={() => setSelected((prev) => [...prev.filter((id) => !inGroup(id, group)), o.id])} />
                    <span className="font-semibold text-[#193456]">{optionImage(o) ? <img src={imageSrc(optionImage(o)!)} alt={o.text} className="h-24 w-32 object-contain" /> : o.text}</span>
                  </label>
                ))}</div>
              </fieldset>
            ))
            : <div className="grid gap-2 lg:grid-cols-2">{question.options.map((o) => (
              <label key={o.id} className={option}>
                <input
                  className="mt-1" type={question.response_mode === 'single_choice' ? 'radio' : 'checkbox'} name={`answer-${question.id}`} checked={selected.includes(o.id)}
                  onChange={(e) => setSelected(question.response_mode === 'single_choice' ? [o.id] : e.target.checked ? [...selected, o.id] : selected.filter((id) => id !== o.id))}
                />
                <span className="font-semibold text-[#193456]"><b className="text-[#2465DE]">{o.id}.</b> {optionImage(o) ? <img src={imageSrc(optionImage(o)!)} alt={o.text} className="mt-2 h-24 w-32 object-contain" /> : o.text}</span>
              </label>
            ))}</div>)}

        </fieldset>
      </div>

      {error && <p role="alert" className="mt-4 rounded-2xl bg-red-50 p-3 font-semibold text-red-700">{error}</p>}
      {uncertain && <button type="button" className={`${primary} mt-3`} disabled={busy} onClick={() => void reveal()}>Kiểm tra lại lời giải</button>}

      {submitted && p.attempts > 0 && p.ai_review && (
        <div role="status" className={`mt-4 rounded-2xl p-4 ${VERDICT[p.ai_review.verdict].box}`}>
          <p className={`text-lg font-black ${VERDICT[p.ai_review.verdict].text}`}>
            🤖 Tí Bot chấm: {p.ai_review.score}/{p.ai_review.max_score} điểm — {VERDICT[p.ai_review.verdict].label}
          </p>
          <p className="mt-1 whitespace-pre-wrap font-semibold text-[#193456]">{p.ai_review.feedback}</p>
          <p className="mt-2 text-xs font-semibold text-[#5A7192]">
            Điểm do Tí Bot (AI) chấm {p.ai_review.has_reference ? 'bằng cách so với lời giải' : 'theo cách Tí Bot tự giải, vì câu này chưa có lời giải mẫu'}. Nếu em thấy chưa đúng, hãy hỏi thầy cô nhé.
          </p>
        </div>
      )}

      {submitted && p.attempts > 0 && !p.ai_review && question.response_mode === 'written' && p.is_correct === null && (
        <div role="status" className="mt-4 rounded-2xl bg-[#EAF2FF] p-4">
          {ai?.state === 'error' ? <>
            <p className="text-lg font-black text-[#2465DE]">📝 Đã lưu bài làm. Tí Bot chưa chấm được câu này.</p>
            <p className="mt-1 text-sm font-semibold text-[#5A7192]">{ai.message}</p>
            <button type="button" onClick={onRetryAi} className="mt-3 rounded-xl border border-[#C9D9F1] bg-white px-4 py-2 text-sm font-extrabold text-[#2465DE] hover:bg-[#F4F8FF]">🤖 Nhờ Tí Bot chấm lại</button>
          </> : <p className="text-lg font-black text-[#2465DE]"><span className="animate-pulse">🤖</span> Tí Bot đang chấm câu này…</p>}
        </div>
      )}

      {submitted && p.attempts > 0 && !p.ai_review && !(question.response_mode === 'written' && p.is_correct === null) && (
        <div role="status" className={`mt-4 rounded-2xl p-4 ${p.is_correct === null ? 'bg-[#EAF2FF]' : p.is_correct ? 'bg-emerald-50' : 'bg-amber-50'}`}>
          <p className={`text-lg font-black ${p.is_correct === null ? 'text-[#2465DE]' : p.is_correct ? 'text-emerald-700' : 'text-amber-700'}`}>
            {p.is_correct === null ? '📝 Đã lưu bài làm — câu này không tự chấm.' : p.is_correct ? '🎉 Đúng rồi, em giỏi lắm!' : '🤔 Chưa đúng. Em hãy xem lời giải để hiểu câu này nhé.'}
          </p>
          <p className="mt-1 text-sm font-semibold text-[#5A7192]">{p.revealed ? 'Em đã xem lời giải câu này.' : question.has_solution ? 'Em có thể xem lời giải bên dưới.' : 'Câu này chưa có lời giải được duyệt.'}</p>
        </div>
      )}

      {!submitted && p.attempts > 0 && <p className="mt-4 text-sm font-semibold text-[#526987]">Câu này đã được lưu trước đây. Hãy hoàn thành các câu còn lại rồi nộp cả bài.</p>}

      {submitted && question.has_solution && !p.revealed && (
        <div className="mt-4">
          <button type="button" onClick={() => void reveal()} disabled={busy || uncertain || !p.reveal_eligible}
            className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#2465DE] transition hover:bg-[#F4F8FF] disabled:cursor-not-allowed disabled:opacity-50">
            💡 Xem lời giải
          </button>
          {!p.reveal_eligible && <p className="mt-2 text-sm text-[#5A7192]">Lời giải chưa sẵn sàng. Hãy tải lại trang nếu em đã nộp cả bài.</p>}
        </div>
      )}
      {submitted && !question.has_solution && <p className="mt-4 text-sm text-[#5A7192]">Câu này chưa có lời giải mẫu để xem. Bài làm của em đã được lưu để trao đổi với thầy cô.</p>}

      {p.solution && (
        <section aria-label="Lời giải" className="mt-4 rounded-2xl bg-emerald-50 p-4">
          <h3 className="mb-2 font-black text-emerald-800">✅ Lời giải để đối chiếu</h3>
          <MarkdownMessage content={p.solution.text} />
          {p.solution.images.map((image, index) => <img key={index} src={imageSrc(image)} alt={`Hình lời giải ${index + 1}`} className="mt-3 max-w-full rounded-xl" />)}
        </section>
      )}

    </article>
  )
}

export default function WorkbookPractice() {
  const { lessonId } = useParams<{ lessonId: string }>()
  const { student } = useAuth()
  const { lesson, loading: lessonLoading, error: lessonError } = useLesson(lessonId)
  const [result, setResult] = useState<{ key: string; questions: WorkbookQuestion[] | null; error: string } | null>(null)
  const [drafts, setDrafts] = useState<Record<string, DraftAnswer>>({})
  const [index, setIndex] = useState(0)
  const [reload, setReload] = useState(0)
  const [submitBusy, setSubmitBusy] = useState(false)
  const [submitError, setSubmitError] = useState('')
  const [submitUncertain, setSubmitUncertain] = useState(false)
  const pendingSubmit = useRef<WorkbookLessonSubmit | null>(null)
  const submitLocked = useRef(false)
  const [aiGrading, setAiGrading] = useState<Record<string, AiGrading>>({})
  const aiRunning = useRef(false)
  // Tăng sau mỗi lần chấm xong (kể cả lỗi) để effect bên dưới xét câu kế tiếp.
  const [aiTick, setAiTick] = useState(0)
  const key = lesson ? `${lesson.id}:${student?.id}:${reload}` : ''

  useEffect(() => {
    if (!lesson) return
    const controller = new AbortController()
    api.workbook(lesson.grade_level, lesson.series_code, lesson.code, controller.signal)
      .then((questions) => {
        if (controller.signal.aborted) return
        setDrafts(Object.fromEntries(questions.map((question) => [question.id, initialAnswer(question)])))
        setSubmitError('')
        setSubmitUncertain(false)
        pendingSubmit.current = null
        setResult({ key, questions, error: '' })
      })
      .catch((cause) => { if (!controller.signal.aborted) setResult({ key, questions: null, error: errorMessage(cause) }) })
    return () => controller.abort()
  }, [lesson, key])

  const current = result?.key === key ? result : null
  const questions = current?.questions ?? null
  const question = questions?.[Math.min(index, questions.length - 1)]
  const submitted = !!questions?.length && questions.every((q) => q.progress.attempts > 0)
  const done = questions?.filter((q) => answerReady(q, drafts[q.id])).length ?? 0
  const correct = questions?.filter((q) => q.progress.is_correct === true).length ?? 0
  const written = questions?.filter((q) => q.response_mode === 'written') ?? []
  const aiDone = written.filter((q) => q.progress.ai_review).length

  // Nộp xong (hoặc mở lại bài đã nộp): nhờ Tí Bot chấm lần lượt từng câu tự luận chưa chấm.
  // Từng câu một để không vượt giới hạn số lần gọi AI mỗi phút.
  const nextToGrade = submitted ? questions?.find((q) => needsAiGrade(q) && !aiGrading[q.id]) : undefined
  useEffect(() => {
    if (!nextToGrade || aiRunning.current) return
    const target = nextToGrade
    const resultKey = key
    aiRunning.current = true
    setAiGrading((current) => ({ ...current, [target.id]: { state: 'pending' } }))
    api.workbookAiGrade(target.id)
      .then((response) => {
        setResult((previous) => previous?.key === resultKey && previous.questions ? {
          ...previous, questions: previous.questions.map((item) => (item.id === target.id ? { ...item, progress: response.progress } : item)),
        } : previous)
        setAiGrading((current) => { const next = { ...current }; delete next[target.id]; return next })
      })
      .catch((cause) => setAiGrading((current) => ({ ...current, [target.id]: { state: 'error', message: errorMessage(cause) } })))
      .finally(() => { aiRunning.current = false; setAiTick((tick) => tick + 1) })
  }, [nextToGrade, key, aiTick])

  async function submitLesson() {
    if (!lesson || !questions?.length || submitted || done !== questions.length || submitLocked.current) return
    submitLocked.current = true
    setSubmitBusy(true)
    setSubmitError('')
    const body = pendingSubmit.current ?? {
      event_id: crypto.randomUUID(),
      answers: questions.map((item) => ({
        question_id: item.id, revision: item.revision,
        selected: drafts[item.id].selected, text: drafts[item.id].text,
      })),
    }
    pendingSubmit.current = body
    try {
      const response = await api.workbookSubmit(lesson.grade_level, lesson.series_code, lesson.code, body)
      pendingSubmit.current = null
      setSubmitUncertain(false)
      setDrafts((previous) => ({ ...previous, ...Object.fromEntries(Object.entries(response.progress)
        .filter(([, progress]) => progress.last_answer)
        .map(([id, progress]) => [id, progress.last_answer!])) }))
      setResult((previous) => previous?.key === key && previous.questions ? {
        ...previous,
        questions: previous.questions.map((item) => ({ ...item, progress: response.progress[item.id] ?? item.progress })),
      } : previous)
    } catch (cause) {
      setSubmitError(errorMessage(cause))
      const uncertain = cause instanceof ApiError && cause.uncertain
      setSubmitUncertain(uncertain)
      if (!uncertain) pendingSubmit.current = null
    } finally {
      submitLocked.current = false
      setSubmitBusy(false)
    }
  }

  return (
    <div className="mx-auto w-full max-w-6xl px-4 pb-10 pt-7 sm:px-7 lg:px-9">
      <div className="flex flex-wrap items-center justify-between gap-3">
        {lesson && <h1 className="min-w-0 text-2xl font-black text-[#193456] sm:text-3xl">{lessonLabel(lesson)}</h1>}
        {lessonId && <Link to={paths.practice(lessonId)} className="shrink-0 rounded-xl border border-[#D8E5F7] bg-white px-4 py-2.5 font-extrabold text-[#2465DE] transition hover:bg-[#F4F8FF]">← Quay lại luyện tập</Link>}
      </div>

      {(lessonLoading || (lesson && !current)) && <div className="mt-6 h-64 animate-pulse rounded-[26px] bg-white" role="status" aria-label="Đang tải câu hỏi" />}
      {(lessonError || current?.error) && (
        <div role="alert" className="mt-6 rounded-[26px] bg-red-50 p-6 text-center font-semibold text-red-700">
          {lessonError || current?.error}
          {current?.error && <button type="button" onClick={() => setReload((value) => value + 1)} className="ml-2 font-extrabold underline">Thử lại</button>}
        </div>
      )}

      {questions && questions.length === 0 && (
        <div className="mt-6 rounded-[26px] border border-[#D8E5F7] bg-white p-10 text-center">
          <p className="text-5xl" aria-hidden="true">📭</p>
          <p className="mt-3 text-lg font-black text-[#193456]">Bài này chưa có câu hỏi vở bài tập trên web</p>
          <p className="mt-1 font-semibold text-[#5A7192]">Em có thể làm các hoạt động trong sách giáo khoa nhé.</p>
        </div>
      )}

      {questions && questions.length > 0 && question && <>
        <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
        <nav aria-label="Chọn câu hỏi" className="flex flex-wrap gap-2">
          {questions.map((q, i) => {
            const active = q.id === question.id
            const tone = submitted && q.progress.is_correct === true ? 'border-emerald-300 bg-emerald-50 text-emerald-700'
              : answerReady(q, drafts[q.id]) ? 'border-amber-300 bg-amber-50 text-amber-700' : 'border-[#D8E5F7] bg-white text-[#526987]'
            return (
              <button key={q.id} type="button" onClick={() => setIndex(i)} aria-current={active ? 'step' : undefined}
                className={`h-11 min-w-11 rounded-xl border-2 px-3 font-black transition ${active ? 'border-[#2465DE] bg-[#2465DE] text-white' : tone}`}>
                {i + 1}
              </button>
            )
          })}
        </nav>
        <div className="ml-auto flex flex-wrap items-center justify-end gap-3 text-sm font-bold text-[#526987]">
          <span className="rounded-full bg-white px-3 py-1.5 shadow-sm">{questions.length} câu</span>
          <span className="rounded-full bg-white px-3 py-1.5 shadow-sm">{submitted ? 'Đã nộp bài' : `Đã trả lời ${done}/${questions.length}`}</span>
          {submitted && <span className="rounded-full bg-emerald-50 px-3 py-1.5 text-emerald-700">Đúng {correct}</span>}
        </div>
        </div>

        <div className="mt-5">
          <Question key={`${key}:${question.id}`} question={question} number={questions.indexOf(question) + 1}
            answer={drafts[question.id] ?? initialAnswer(question)} submitted={submitted}
            submitting={submitBusy || submitUncertain}
            onAnswer={(answer) => setDrafts((current) => ({ ...current, [question.id]: answer }))}
            onUpdate={(updated) => setResult((prev) => (prev ? { ...prev, questions: prev.questions?.map((q) => (q.id === updated.id ? updated : q)) ?? null } : prev))}
            ai={aiGrading[question.id]}
            onRetryAi={() => setAiGrading((current) => { const next = { ...current }; delete next[question.id]; return next })} />
        </div>

        <div className="mt-5 flex justify-between gap-3">
          <button type="button" onClick={() => setIndex((i) => Math.max(0, i - 1))} disabled={questions.indexOf(question) === 0}
            className="rounded-xl border border-[#D8E5F7] bg-white px-5 py-3 font-bold text-[#2465DE] disabled:opacity-40">← Câu trước</button>
          <button type="button" onClick={() => setIndex((i) => Math.min(questions.length - 1, i + 1))} disabled={questions.indexOf(question) === questions.length - 1}
            className={primary}>Câu tiếp theo →</button>
        </div>
        <section className="mt-5 rounded-[26px] border border-[#D8E5F7] bg-white p-5 sm:p-6">
          {submitted ? (
            <>
              <p role="status" className="font-bold text-emerald-700">✅ Bài đã nộp. Có {questions.filter((item) => item.has_solution).length}/{questions.length} câu có lời giải để xem.</p>
              {written.length > 0 && <p className="mt-1 text-sm font-semibold text-[#526987]">🤖 Tí Bot đã chấm {aiDone}/{written.length} câu tự luận{aiDone < written.length ? ' — em chờ một chút nhé.' : '.'}</p>}
            </>
          ) : <>
            <p className="font-bold text-[#193456]">Trả lời đủ {questions.length} câu rồi nộp cả bài một lần.</p>
            <p className="mt-1 text-sm text-[#5A7192]">Đã trả lời {done}/{questions.length} câu. Sau khi nộp, em không thể sửa câu trả lời.</p>
            {submitError && <p role="alert" className="mt-3 rounded-xl bg-red-50 p-3 font-semibold text-red-700">{submitError}</p>}
            <button type="button" onClick={() => void submitLesson()} disabled={submitBusy || submitUncertain || done !== questions.length}
              className={`${primary} mt-4`}>{submitBusy ? 'Đang nộp…' : 'Nộp bài'}</button>
            {submitUncertain && <button type="button" onClick={() => void submitLesson()} disabled={submitBusy}
              className="ml-3 rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#2465DE]">Kiểm tra lại bài đã gửi</button>}
          </>}
        </section>
      </>}
    </div>
  )
}
