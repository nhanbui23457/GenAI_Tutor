import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import MarkdownMessage from '../components/ai/MarkdownMessage'
import { api, ApiError, errorMessage, type WorkbookEvent, type WorkbookQuestion } from '../lib/api'
import { paths } from '../lib/routes'
import { lessonLabel, useLesson } from '../lib/useLesson'

/*
 * Luyện vở bài tập (GET /workbook/lessons/:grade/:series/:code).
 * Bài làm lưu theo tài khoản; câu chọn đáp án / sắp xếp / điền được chấm theo lời giải
 * nguồn, câu tự luận chỉ lưu để đối chiếu. Không dùng AI để chấm.
 * Dựa trên trang WorkbookPractice của nhánh dev (commit b80dd22), làm lại theo giao diện hiện tại.
 */

const primary = 'rounded-xl bg-[#2465DE] px-5 py-3 font-extrabold text-white transition hover:bg-[#1954C5] disabled:cursor-not-allowed disabled:opacity-50'
const option = 'flex cursor-pointer items-start gap-3 rounded-2xl border-2 border-[#E0EAF8] bg-white p-3.5 transition hover:border-[#B9CEED] has-[:checked]:border-[#2465DE] has-[:checked]:bg-[#EAF2FF]'
const imageSrc = (url: string) => (url.startsWith('/api/v1/') ? api.workbookImage(url) : url)

const MODE_HINT: Record<WorkbookQuestion['response_mode'], string> = {
  single_choice: 'Chọn một ý đúng',
  multiple_choice: 'Chọn tất cả ý đúng',
  ordering: 'Sắp xếp các bước bằng nút ↑ ↓',
  matching: 'Chọn mục tương ứng cho từng ý',
  fill: 'Điền câu trả lời ngắn vào từng ô',
  written: 'Viết câu trả lời của em',
}

function Question({ question, number, onUpdate }: { question: WorkbookQuestion; number: number; onUpdate: (question: WorkbookQuestion) => void }) {
  const p = question.progress
  const [selected, setSelected] = useState<string[]>(p.last_answer?.selected ?? (question.response_mode === 'ordering' ? question.options.map((o) => o.id) : []))
  const [text, setText] = useState(p.last_answer?.text ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [uncertain, setUncertain] = useState(false)
  const [imageFailed, setImageFailed] = useState(false)
  // Giữ nguyên sự kiện khi gửi lại sau lỗi mạng, để máy chủ nhận ra là cùng một lần nộp.
  const pending = useRef<WorkbookEvent | null>(null)
  const locked = useRef(false)

  const groups = [...new Set(question.options.flatMap((o) => (o.group ? [o.group] : [])))]
  const inGroup = (id: string, group: string) => question.options.some((o) => o.id === id && o.group === group)
  const completeGroups = groups.every((group) => selected.some((id) => inGroup(id, group)))
  const fillValue = (id: string) => selected.find((value) => value.startsWith(`${id}:`))?.slice(id.length + 1) ?? ''
  const completeFields = question.response_mode !== 'fill' || question.options.every((o) => fillValue(o.id).trim())
  const ready = question.response_mode === 'written' ? !!text.trim() : selected.length > 0 && completeGroups && completeFields
  const disabled = busy || uncertain || imageFailed

  async function send(action: 'submit' | 'reveal') {
    if (locked.current) return
    locked.current = true
    setBusy(true)
    setError('')
    const event = pending.current ?? {
      event_id: crypto.randomUUID(), revision: question.revision, expected_version: p.version, action,
      ...(action === 'submit' ? { selected, text } : {}),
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
    <article className="rounded-[26px] border border-[#D8E5F7] bg-white p-5 shadow-[0_5px_18px_rgba(30,65,115,0.05)] sm:p-7">
      <div className="flex flex-wrap items-center gap-3">
        <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#EAF2FF] text-lg font-black text-[#2465DE]">{number}</span>
        <h2 className="min-w-0 flex-1 text-xl font-black text-[#193456]">{question.title}</h2>
        <span className="rounded-full bg-[#F1F5FC] px-3 py-1 text-xs font-extrabold text-[#526987]">{question.source_kind}</span>
      </div>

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
          onError={() => { setImageFailed(true); setError('Chưa tải được hình của câu hỏi. Em tải lại trang rồi làm bài nhé.') }}
        />
      ))}

      <form onSubmit={(event) => { event.preventDefault(); void send('submit') }} className="mt-5">
        <fieldset disabled={disabled} className="space-y-3">
          <legend className="mb-3 font-extrabold text-[#526987]">✏️ {groups.length && question.response_mode !== 'matching' ? 'Chọn một phương án cho từng ý' : MODE_HINT[question.response_mode]}</legend>

          {question.response_mode === 'written' && <>
            <textarea aria-label="Bài làm của em" value={text} onChange={(e) => setText(e.target.value)} maxLength={6000} rows={5} className="w-full rounded-2xl border-2 border-[#E0EAF8] p-3.5 text-base outline-none focus:border-[#2465DE]" />
            <p className="text-sm text-[#5A7192]">Câu này không tự chấm. Em lưu bài làm rồi đối chiếu với lời giải hoặc nhờ thầy cô xem giúp.</p>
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
              <fieldset key={group} className="space-y-2 rounded-2xl border-2 border-[#E0EAF8] p-3.5">
                <legend className="px-1 font-bold text-[#193456]">{group}</legend>
                {question.options.filter((o) => o.group === group).map((o) => (
                  <label key={o.id} className={option}>
                    <input type="radio" className="mt-1" name={`answer-${question.id}-${group}`} checked={selected.includes(o.id)}
                      onChange={() => setSelected((prev) => [...prev.filter((id) => !inGroup(id, group)), o.id])} />
                    <span className="font-semibold text-[#193456]">{o.text}</span>
                  </label>
                ))}
              </fieldset>
            ))
            : question.options.map((o) => (
              <label key={o.id} className={option}>
                <input
                  className="mt-1" type={question.response_mode === 'single_choice' ? 'radio' : 'checkbox'} name={`answer-${question.id}`} checked={selected.includes(o.id)}
                  onChange={(e) => setSelected(question.response_mode === 'single_choice' ? [o.id] : e.target.checked ? [...selected, o.id] : selected.filter((id) => id !== o.id))}
                />
                <span className="font-semibold text-[#193456]"><b className="text-[#2465DE]">{o.id}.</b> {o.text}</span>
              </label>
            )))}

          <button type="submit" className={primary} disabled={disabled || !ready}>
            {busy ? 'Đang lưu…' : p.attempts ? 'Nộp lại' : 'Nộp bài'}
          </button>
        </fieldset>
      </form>

      {error && <p role="alert" className="mt-4 rounded-2xl bg-red-50 p-3 font-semibold text-red-700">{error}</p>}
      {uncertain && <button type="button" className={`${primary} mt-3`} disabled={busy} onClick={() => void send('submit')}>Kiểm tra lại bài đã gửi</button>}

      {p.attempts > 0 && (
        <div role="status" className={`mt-4 rounded-2xl p-4 ${p.is_correct === null ? 'bg-[#EAF2FF]' : p.is_correct ? 'bg-emerald-50' : 'bg-amber-50'}`}>
          <p className={`text-lg font-black ${p.is_correct === null ? 'text-[#2465DE]' : p.is_correct ? 'text-emerald-700' : 'text-amber-700'}`}>
            {p.is_correct === null ? '📝 Đã lưu bài làm — câu này không tự chấm.' : p.is_correct ? '🎉 Đúng rồi, em giỏi lắm!' : '🤔 Chưa đúng. Em đọc lại đề và thử lại nhé.'}
          </p>
          <p className="mt-1 text-sm font-semibold text-[#5A7192]">Đã nộp {p.attempts} lần.{p.revealed ? ' Em đã xem lời giải câu này.' : ''}</p>
        </div>
      )}

      {question.has_solution && !p.revealed && (
        <div className="mt-4">
          <button type="button" onClick={() => void send('reveal')} disabled={busy || uncertain || !p.reveal_eligible}
            className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#2465DE] transition hover:bg-[#F4F8FF] disabled:cursor-not-allowed disabled:opacity-50">
            💡 Xem lời giải
          </button>
          {!p.reveal_eligible && <p className="mt-2 text-sm text-[#5A7192]">{question.response_mode === 'written' ? 'Em lưu bài làm trước rồi mới đối chiếu lời giải.' : 'Lời giải mở khi em làm đúng hoặc sau 3 lần thử.'}</p>}
        </div>
      )}
      {!question.has_solution && <p className="mt-4 text-sm text-[#5A7192]">Câu này chưa có lời giải trên web. Bài làm được lưu để em trao đổi với thầy cô.</p>}

      {p.solution && (
        <section aria-label="Lời giải" className="mt-4 rounded-2xl bg-emerald-50 p-4">
          <h3 className="mb-2 font-black text-emerald-800">✅ Lời giải để đối chiếu</h3>
          <MarkdownMessage content={p.solution.text} />
          {p.solution.images.map((image, index) => <img key={index} src={imageSrc(image)} alt={`Hình lời giải ${index + 1}`} className="mt-3 max-w-full rounded-xl" />)}
        </section>
      )}

      <p className="mt-4 text-xs font-semibold text-[#91A2BA]">Nguồn: {question.source_title}{question.source_locator ? ` · ${question.source_locator}` : ''}</p>
    </article>
  )
}

export default function WorkbookPractice() {
  const { lessonId } = useParams<{ lessonId: string }>()
  const { student } = useAuth()
  const { lesson, loading: lessonLoading, error: lessonError } = useLesson(lessonId)
  const [result, setResult] = useState<{ key: string; questions: WorkbookQuestion[] | null; error: string } | null>(null)
  const [index, setIndex] = useState(0)
  const [reload, setReload] = useState(0)
  const key = lesson ? `${lesson.id}:${student?.id}:${reload}` : ''

  useEffect(() => {
    if (!lesson) return
    const controller = new AbortController()
    api.workbook(lesson.grade_level, lesson.series_code, lesson.code, controller.signal)
      .then((questions) => { if (!controller.signal.aborted) setResult({ key, questions, error: '' }) })
      .catch((cause) => { if (!controller.signal.aborted) setResult({ key, questions: null, error: errorMessage(cause) }) })
    return () => controller.abort()
  }, [lesson, key])

  const current = result?.key === key ? result : null
  const questions = current?.questions ?? null
  const question = questions?.[Math.min(index, questions.length - 1)]
  const done = questions?.filter((q) => q.progress.attempts > 0).length ?? 0
  const correct = questions?.filter((q) => q.progress.is_correct === true).length ?? 0

  return (
    <div className="mx-auto w-full max-w-4xl px-4 pb-10 pt-7 sm:px-7">
      {lessonId && <Link to={paths.practice(lessonId)} className="font-extrabold text-[#2465DE] hover:underline">← Quay lại luyện tập</Link>}

      <section className="mt-4 flex min-h-[120px] items-center justify-between gap-4 rounded-[26px] bg-[#E7F5ED] px-5 py-5 sm:px-7">
        <div>
          <p className="mb-1 text-sm font-extrabold uppercase tracking-wider text-emerald-700">Vở bài tập{lesson ? ` · Lớp ${lesson.grade_level}` : ''}</p>
          <h1 className="text-2xl font-black text-[#193456] sm:text-3xl">{lesson ? lessonLabel(lesson) : 'Luyện vở bài tập'}</h1>
          <p className="mt-1 font-semibold text-[#5A7192]">Làm bài trong vở bài tập ngay trên web, bài làm được lưu theo tài khoản của em.</p>
        </div>
        <span className="hidden text-6xl sm:block" aria-hidden="true">📒</span>
      </section>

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
        <div className="mt-6 flex flex-wrap items-center gap-3 text-sm font-bold text-[#526987]">
          <span className="rounded-full bg-white px-3 py-1.5 shadow-sm">{questions.length} câu</span>
          <span className="rounded-full bg-white px-3 py-1.5 shadow-sm">Đã nộp {done}</span>
          <span className="rounded-full bg-emerald-50 px-3 py-1.5 text-emerald-700">Đúng {correct}</span>
        </div>

        <nav aria-label="Chọn câu hỏi" className="mt-4 flex flex-wrap gap-2">
          {questions.map((q, i) => {
            const active = q.id === question.id
            const tone = q.progress.is_correct === true ? 'border-emerald-300 bg-emerald-50 text-emerald-700'
              : q.progress.attempts ? 'border-amber-300 bg-amber-50 text-amber-700' : 'border-[#D8E5F7] bg-white text-[#526987]'
            return (
              <button key={q.id} type="button" onClick={() => setIndex(i)} aria-current={active ? 'step' : undefined}
                className={`h-11 min-w-11 rounded-xl border-2 px-3 font-black transition ${active ? 'border-[#2465DE] bg-[#2465DE] text-white' : tone}`}>
                {i + 1}
              </button>
            )
          })}
        </nav>

        <div className="mt-5">
          <Question key={`${key}:${question.id}`} question={question} number={questions.indexOf(question) + 1}
            onUpdate={(updated) => setResult((prev) => (prev ? { ...prev, questions: prev.questions?.map((q) => (q.id === updated.id ? updated : q)) ?? null } : prev))} />
        </div>

        <div className="mt-5 flex justify-between gap-3">
          <button type="button" onClick={() => setIndex((i) => Math.max(0, i - 1))} disabled={questions.indexOf(question) === 0}
            className="rounded-xl border border-[#D8E5F7] bg-white px-5 py-3 font-bold text-[#2465DE] disabled:opacity-40">← Câu trước</button>
          <button type="button" onClick={() => setIndex((i) => Math.min(questions.length - 1, i + 1))} disabled={questions.indexOf(question) === questions.length - 1}
            className={primary}>Câu tiếp theo →</button>
        </div>
      </>}
    </div>
  )
}
