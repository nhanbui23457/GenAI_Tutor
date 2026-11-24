import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import MarkdownMessage from '../components/ai/MarkdownMessage'
import { api, ApiError, errorMessage, type WorkbookEvent, type WorkbookQuestion } from '../lib/api'

const buttonClass = 'rounded-xl bg-[#2465DE] px-5 py-3 font-bold text-white disabled:opacity-50'

function Question({ question, onUpdate }: { question: WorkbookQuestion; onUpdate: (question: WorkbookQuestion) => void }) {
  const [selected, setSelected] = useState(question.progress.last_answer?.selected ?? (question.response_mode === 'ordering' ? question.options.map(o => o.id) : []))
  const [text, setText] = useState(question.progress.last_answer?.text ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [uncertain, setUncertain] = useState(false)
  const [imageFailed, setImageFailed] = useState(false)
  const pending = useRef<WorkbookEvent | null>(null)
  const locked = useRef(false)
  const p = question.progress
  const groups = [...new Set(question.options.flatMap(o => o.group ? [o.group] : []))]
  const completeGroups = groups.every(group => question.options.some(o => o.group === group && selected.includes(o.id)))
  const completeFields = question.response_mode !== 'fill' || question.options.every(option =>
    selected.some(value => value.startsWith(`${option.id}:`) && value.slice(option.id.length + 1).trim()))

  async function send(action: 'submit' | 'reveal') {
    if (locked.current) return
    locked.current = true
    setBusy(true)
    setError('')
    const event = pending.current ?? { event_id: crypto.randomUUID(), revision: question.revision,
      expected_version: p.version, action, ...(action === 'submit' ? { selected, text } : {}) }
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
    } finally { locked.current = false; setBusy(false) }
  }

  return <article className="mt-5 space-y-5 rounded-2xl border border-[#D8E5F7] bg-white p-5 sm:p-7">
    <h2 className="text-xl font-bold">{question.title}</h2>
    {question.source_note && <p className="rounded-xl bg-amber-50 p-3 text-sm text-amber-900">{question.source_note}</p>}
    {!!p.previous_submissions?.length && <details className="rounded-xl bg-amber-50 p-4">
      <summary className="cursor-pointer font-bold">Bài làm ở phiên bản trước ({p.previous_submissions.length})</summary>
      <p className="mt-2 text-sm">Đề hoặc cách chấm đã được cập nhật. Bài làm cũ vẫn được giữ dưới đây; em làm lại để có kết quả theo phiên bản mới.</p>
      {p.previous_submissions.map((saved, index) => <div key={`${saved.revision}:${index}`} className="mt-3 whitespace-pre-wrap border-t border-amber-200 pt-3">
        <p className="text-sm">Phiên bản {saved.revision.slice(0, 8)} · {saved.attempts} lượt nộp</p>
        <p>{saved.last_answer?.text || (saved.last_answer?.selected.length ? `Các ý đã chọn: ${saved.last_answer.selected.join(', ')}` : 'Chưa có câu trả lời.')}</p>
      </div>)}
    </details>}
    {question.context.map((c, i) => <aside key={i} className="rounded-xl bg-blue-50 p-4"><p className="mb-2 font-bold">Thông tin dùng cho câu hỏi</p><MarkdownMessage content={c.content} /></aside>)}
    <MarkdownMessage content={question.prompt} />
    {question.images.map((url, index) => <img key={url} src={api.workbookImage(url)} alt={`Hình câu hỏi ${index + 1}`} className="h-auto max-w-full" onError={() => { setImageFailed(true); setError('Chưa tải được hình câu hỏi. Em hãy tải lại trang trước khi làm bài.') }} />)}
    <form onSubmit={event => { event.preventDefault(); void send('submit') }}>
      <fieldset disabled={busy || uncertain || imageFailed} className="space-y-3">
        <legend className="mb-3 font-bold">{question.response_mode === 'fill' ? 'Điền câu trả lời ngắn vào từng ô' : groups.length ? 'Chọn một phương án cho từng ý dưới đây' : question.response_mode === 'ordering' ? 'Sắp xếp các bước bằng nút lên / xuống' : question.response_mode === 'multiple_choice' ? 'Chọn tất cả ý phù hợp' : question.response_mode === 'written' ? 'Câu trả lời / mô tả cách em thực hành' : 'Chọn một ý phù hợp'}</legend>
        {question.response_mode === 'written' ? <>
          <textarea aria-label="Bài làm của em" value={text} onChange={e => setText(e.target.value)} maxLength={6000} required rows={5} className="w-full rounded-xl border border-[#B9CEED] p-3" />
          <p className="text-sm text-[#5A7192]">Bài này không tự chấm đúng/sai. Em lưu câu trả lời rồi đối chiếu với lời giải hoặc nhờ thầy cô kiểm tra. Với bài thực hành, hãy thao tác trên phần mềm theo đề bài.</p>
        </> : question.response_mode === 'fill' ? question.options.map(option => <label key={option.id} className="block space-y-2 rounded-xl border p-3">
          <span className="block font-bold">{option.text}</span>
          <input aria-label={option.text} required maxLength={200} autoComplete="off" className="w-full rounded-lg border p-3"
            value={selected.find(value => value.startsWith(`${option.id}:`))?.slice(option.id.length + 1) ?? ''}
            onChange={event => setSelected(previous => [...previous.filter(value => !value.startsWith(`${option.id}:`)), `${option.id}:${event.target.value}`])} />
        </label>) : question.response_mode === 'ordering' ? <ol className="space-y-2">{selected.map((id, index) => <li key={id} className="flex items-center gap-2 rounded-xl border p-3">
          <span className="flex-1">{index + 1}. {question.options.find(o => o.id === id)?.text}</span>
          {[-1, 1].map(delta => <button key={delta} type="button" aria-label={`${delta < 0 ? 'Đưa lên' : 'Đưa xuống'} bước ${id}`} disabled={busy || uncertain || index + delta < 0 || index + delta >= selected.length} className="rounded-lg border px-3 py-2 disabled:opacity-30" onClick={() => { const copy = [...selected]; [copy[index], copy[index + delta]] = [copy[index + delta], copy[index]]; setSelected(copy) }}>{delta < 0 ? '↑' : '↓'}</button>)}
        </li>)}</ol> : question.response_mode === 'matching' ? groups.map(group => <label key={group} className="block space-y-2 rounded-xl border p-3">
          <span className="block font-bold">{group}</span>
          <select aria-label={group} required className="w-full rounded-lg border bg-white p-3" value={selected.find(id => question.options.some(o => o.id === id && o.group === group)) ?? ''} onChange={event => setSelected(previous => [
            ...previous.filter(id => !question.options.some(o => o.id === id && o.group === group)),
            ...(event.target.value ? [event.target.value] : []),
          ])}>
            <option value="">Chọn mục tương ứng ở cột bên phải…</option>
            {question.options.filter(o => o.group === group).map(option => <option key={option.id} value={option.id}>{option.text}</option>)}
          </select>
        </label>) : groups.length > 0 ? groups.map(group => <fieldset key={group} className="space-y-2 rounded-xl border p-3">
          <legend className="px-1 font-bold">{group}</legend>
          {question.options.filter(o => o.group === group).map(option => <label key={option.id} className="flex cursor-pointer items-start gap-3 p-2">
            <input type="radio" name={`answer-${question.id}-${group}`} checked={selected.includes(option.id)} onChange={() => setSelected(previous => [...previous.filter(id => !question.options.some(o => o.id === id && o.group === group)), option.id])} />
            <span>{option.text}</span>
          </label>)}
        </fieldset>) : question.options.map(option => <label key={option.id} className="flex cursor-pointer items-start gap-3 rounded-xl border p-3">
          <input className="mt-1" type={question.response_mode === 'single_choice' ? 'radio' : 'checkbox'} name={`answer-${question.id}`} checked={selected.includes(option.id)} onChange={e => setSelected(question.response_mode === 'single_choice' ? [option.id] : e.target.checked ? [...selected, option.id] : selected.filter(id => id !== option.id))} />
          <span>{option.id}. {option.text}</span>
        </label>)}
        <button className={buttonClass} disabled={busy || uncertain || !completeGroups || !completeFields || (question.response_mode !== 'written' && selected.length === 0)} type="submit">{busy ? 'Đang lưu…' : p.attempts ? 'Nộp lại bài' : 'Nộp bài'}</button>
      </fieldset>
    </form>
    {error && <p role="alert" className="rounded-xl bg-red-50 p-3 text-red-800">{error}</p>}
    {uncertain && <button className={buttonClass} disabled={busy} onClick={() => void send('submit')}>Kiểm tra lại bài đã gửi</button>}
    {p.attempts > 0 && <div role="status" className="rounded-xl bg-blue-50 p-4">
      <p className="font-bold">{p.is_correct === null ? 'Đã lưu bài làm — chưa chấm điểm.' : p.is_correct ? 'Đúng rồi!' : 'Chưa đúng. Em hãy đọc lại đề và thử lại.'}</p>
      <p className="mt-1 text-sm">Đã lưu {p.attempts} lượt làm bài.{p.revealed ? ' Em đã mở lời giải của câu này.' : ''}</p>
    </div>}
    {question.has_solution && !p.revealed && <div>
      <button className={buttonClass} disabled={busy || uncertain || !p.reveal_eligible} onClick={() => void send('reveal')}>Xem lời giải</button>
      {!p.reveal_eligible && <p className="mt-2 text-sm text-[#5A7192]">{question.response_mode === 'written' ? 'Lưu bài làm trước khi đối chiếu.' : 'Lời giải mở sau khi trả lời đúng hoặc sau 3 lượt thử.'}</p>}
    </div>}
    {!question.has_solution && <p className="text-sm text-[#5A7192]">Câu này chưa có lời giải đã kiểm tra trên web. Bài làm được lưu để em trao đổi với thầy cô.</p>}
    {p.solution && <section aria-label="Lời giải" className="rounded-xl bg-green-50 p-4"><h3 className="mb-3 font-bold">Lời giải để đối chiếu</h3><MarkdownMessage content={p.solution.text} />{p.solution.images.map((image, index) => <img key={index} src={image} alt={`Hình lời giải ${index + 1}`} className="max-w-full" />)}</section>}
    <p className="text-xs text-[#5A7192]">Nguồn: {question.source_title} · {question.title}</p>
  </article>
}

export default function WorkbookPractice() {
  const { grade = '', series = '', lessonCode = '' } = useParams()
  const { student } = useAuth()
  const [questions, setQuestions] = useState<WorkbookQuestion[] | null>(null)
  const [index, setIndex] = useState(0)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    setQuestions(null); setError(''); setIndex(0)
    api.workbook(grade, series, lessonCode, controller.signal).then(rows => {
      if (!controller.signal.aborted) setQuestions(rows)
    }).catch(cause => { if (!controller.signal.aborted) setError(errorMessage(cause)) })
    return () => controller.abort()
  }, [grade, series, lessonCode, student?.id, reload])
  const current = questions?.[index]
  return <main className="mx-auto max-w-4xl px-5 py-8">
    <Link to={`/lessons/${grade}/${series}/${lessonCode}`} className="font-bold text-[#2465DE]">← Quay lại bài học</Link>
    <h1 className="mt-5 text-3xl font-black">Luyện tập theo {questions?.[0]?.source_kind ?? 'SGK/VBT'} · Lớp {grade} · {lessonCode}</h1>
    <p className="mt-2 text-[#5A7192]">Bài làm được lưu theo tài khoản. Chấm câu chọn đáp án và sắp xếp theo lời giải nguồn; câu viết cần đối chiếu. Không sử dụng AI để chấm.</p>
    {error && <p role="alert" className="mt-5 text-red-800">{error}</p>}
    <button onClick={() => setReload(value => value + 1)} className="mt-3 font-bold text-[#2465DE]">Tải lại bài đã lưu</button>
    {!questions && !error && <p role="status" className="mt-5">Đang tải câu hỏi và bài làm…</p>}
    {questions && <>
      <p className="mt-4">{questions.length} câu đã đưa lên web · {questions.filter(q => q.progress.attempts > 0).length} câu đã nộp · {questions.filter(q => q.progress.status === 'needs_review').length} câu cần đối chiếu.</p>
      {questions.length === 0 && <p className="mt-4">Bài này chưa có câu hỏi tương tác. Em có thể đọc hoạt động trong SGK.</p>}
      <nav aria-label="Chọn câu hỏi" className="mt-4 flex flex-wrap gap-2">{questions.map((q, i) => <button key={q.id} aria-current={i === index ? 'step' : undefined} className={`rounded-lg border px-4 py-2 ${i === index ? 'bg-[#2465DE] text-white' : 'bg-white'}`} onClick={() => setIndex(i)}>Câu {i + 1}{q.progress.attempts ? ' •' : ''}</button>)}</nav>
      {current && <Question key={`${student?.id}:${current.id}:${reload}`} question={current} onUpdate={updated => setQuestions(rows => rows?.map(q => q.id === updated.id ? updated : q) ?? null)} />}
    </>}
  </main>
}
