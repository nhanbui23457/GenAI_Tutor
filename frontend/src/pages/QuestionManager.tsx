import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { useSearchParams } from 'react-router-dom'
import AdminGradeCard from '../components/admin/AdminGradeCard'
import LessonContentEditor from '../components/admin/LessonContentEditor'
import LessonContent from '../components/LessonContent'
import { api, errorMessage, type AdminExercise, type AdminKnowledgeUnit, type AdminWorkbookQuestion, type CognitiveLevel, type ExerciseQuestionType, type LessonCatalogItem } from '../lib/api'
import { REVIEW_LABEL, blankForm, fromExercise, isWorkbookRow, rawChoices, toExerciseInput, usesItems, usesOptions, validateForm, type QuestionForm } from '../lib/exerciseForm'
import { GRADE_OPTIONS, isSupportedGrade } from '../lib/grades'
import { TOPIC_THEMES, groupTopics, useGradeLessons } from '../lib/useGradeLessons'

/*
 * Quản lý câu hỏi: Lớp → Chủ đề → Bài học → Câu hỏi của bài. Dữ liệu và thay đổi qua API quản trị:
 * GET /admin/lessons/:id/exercises, POST/PATCH/DELETE /admin/exercises, PUT /admin/exercises/:id/hints,
 * GET /admin/knowledge-units; gắn kiến thức cho câu vở bài tập: /admin/workbook/questions/:id/knowledge.
 * Vị trí đang xem nằm trên URL (?grade=3&topic=…&lesson=…).
 */

const TYPES: Record<ExerciseQuestionType, { label: string; icon: string; color: string }> = {
  multiple_choice: { label: 'Trắc nghiệm', icon: '🔘', color: 'bg-[#EAF2FF] text-[#2465DE]' },
  true_false: { label: 'Đúng / Sai', icon: '✅', color: 'bg-emerald-50 text-emerald-700' },
  image: { label: 'Chọn hình', icon: '🖼️', color: 'bg-pink-50 text-pink-700' },
  matching: { label: 'Nối cặp', icon: '🔗', color: 'bg-violet-50 text-violet-700' },
  drag_drop: { label: 'Kéo thả theo thứ tự', icon: '🧲', color: 'bg-orange-50 text-orange-700' },
  fill_answer: { label: 'Điền đáp án', icon: '✏️', color: 'bg-amber-50 text-amber-700' },
  ordering: { label: 'Sắp xếp thứ tự', icon: '🔢', color: 'bg-sky-50 text-sky-700' },
  scenario: { label: 'Tình huống', icon: '🎭', color: 'bg-teal-50 text-teal-700' },
}
const LEVELS: Record<CognitiveLevel, string> = { recognition: 'Nhận biết', understanding: 'Thông hiểu', application: 'Vận dụng' }

const input = 'w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 text-base font-medium text-[#193456] outline-none transition focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100'
const smallInput = 'min-w-0 flex-1 rounded-xl border border-[#D8E5F7] bg-white px-3 py-2.5 text-base text-[#193456] outline-none transition focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100'
const primaryBtn = 'shrink-0 rounded-2xl bg-[#2465DE] px-5 py-3 font-extrabold text-white shadow-sm transition hover:bg-blue-700'
const backBtn = 'shrink-0 rounded-2xl border border-[#D8E5F7] bg-white px-5 py-3 font-extrabold text-[#2465DE] transition hover:bg-[#F4F8FF]'
const searchBox = 'w-full rounded-2xl border border-[#D8E5F7] bg-[#F9FBFF] px-4 py-3 text-[#193456] outline-none transition placeholder:text-[#91A2BA] focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100 sm:w-72'
const iconBtn = 'flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[#D8E5F7] text-[#526987] transition hover:bg-[#F4F8FF] disabled:opacity-30'

const plainText = (markdown: string) => markdown
  .replace(/!\[[^\]]*\]\([^)]*\)/g, '🖼️')
  .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
  .replace(/[#>*_`|-]+/g, ' ')
  .replace(/\s+/g, ' ')
  .trim()

/* ---------- Khung dùng chung ---------- */

function Modal({ eyebrow, title, onClose, children, size = 'max-w-xl' }: { eyebrow: string; title: string; onClose: () => void; children: ReactNode; size?: string }) {
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => { if (event.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-[#102744]/50 p-4 sm:items-center sm:p-6" onClick={onClose}>
      <div role="dialog" aria-modal="true" aria-label={title} onClick={(event) => event.stopPropagation()} className={`my-auto w-full ${size} rounded-3xl bg-white p-5 shadow-2xl sm:p-7`}>
        <div className="mb-6 flex items-start justify-between gap-4">
          <div className="min-w-0">
            <p className="truncate text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">{eyebrow}</p>
            <h2 className="mt-1 text-2xl font-black text-[#193456]">{title}</h2>
          </div>
          <button type="button" onClick={onClose} aria-label="Đóng" className="shrink-0 rounded-xl bg-[#F1F5FC] px-3 py-2 font-bold text-[#5A7192] transition hover:bg-[#E4ECF8]">Đóng ✕</button>
        </div>
        {children}
      </div>
    </div>
  )
}

function PageHeader({ icon, iconBg, title, subtitle, back, onBack }: { icon: string; iconBg: string; title: string; subtitle: string; back: string; onBack: () => void }) {
  return (
    <header className="mb-7 flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex items-center gap-4">
        <div className={`flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl text-3xl ${iconBg}`}>{icon}</div>
        <div>
          <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">{title}</h1>
          <p className="mt-1 text-base font-semibold text-[#5A7192] sm:text-lg">{subtitle}</p>
        </div>
      </div>
      <button type="button" onClick={onBack} className={backBtn}>{back}</button>
    </header>
  )
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <fieldset className="grid gap-3 rounded-2xl border border-[#E0EAF8] p-4 sm:p-5">
      <legend className="px-2 text-base font-black text-[#193456]">{title}</legend>
      {children}
    </fieldset>
  )
}

function ListEditor({ values, onChange, placeholder, min = 1, ordered = false, renderLead }: {
  values: string[]; onChange: (values: string[]) => void; placeholder: (index: number) => string
  min?: number; ordered?: boolean; renderLead?: (index: number) => ReactNode
}) {
  const set = (index: number, value: string) => onChange(values.map((item, i) => (i === index ? value : item)))
  const move = (index: number, by: number) => {
    const next = [...values]
    ;[next[index], next[index + by]] = [next[index + by], next[index]]
    onChange(next)
  }
  return (
    <div className="grid gap-2">
      {values.map((value, index) => (
        <div key={index} className="flex items-center gap-2">
          {renderLead?.(index)}
          <input value={value} onChange={(event) => set(index, event.target.value)} placeholder={placeholder(index)} aria-label={placeholder(index)} className={smallInput} />
          {ordered && <>
            <button type="button" onClick={() => move(index, -1)} disabled={index === 0} aria-label="Lên trên" className={iconBtn}>↑</button>
            <button type="button" onClick={() => move(index, 1)} disabled={index === values.length - 1} aria-label="Xuống dưới" className={iconBtn}>↓</button>
          </>}
          <button type="button" onClick={() => onChange(values.filter((_, i) => i !== index))} disabled={values.length <= min} aria-label="Xóa dòng" className={`${iconBtn} hover:text-red-600`}>✕</button>
        </div>
      ))}
      <button type="button" onClick={() => onChange([...values, ''])} className="justify-self-start rounded-xl border-2 border-dashed border-[#D8E5F7] px-4 py-2 text-sm font-extrabold text-[#2465DE] transition hover:border-[#2465DE] hover:bg-[#F4F8FF]">+ Thêm dòng</button>
    </div>
  )
}

/* ---------- Form câu hỏi ---------- */

function QuestionFormModal({ lesson, initial, units, onSaved, onCancel }: {
  lesson: LessonCatalogItem; initial: AdminExercise | null; units: AdminKnowledgeUnit[]
  onSaved: () => Promise<void>; onCancel: () => void
}) {
  const start = initial ? (fromExercise(initial) ?? blankForm()) : blankForm()
  const [q, setQ] = useState<QuestionForm>(start)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = <K extends keyof QuestionForm>(key: K, value: QuestionForm[K]) => { setQ((current) => ({ ...current, [key]: value })); setError('') }
  const dirty = JSON.stringify(q) !== JSON.stringify(start)
  const cancel = () => { if (!dirty || window.confirm('Bỏ các thay đổi chưa lưu?')) onCancel() }

  async function submit(event: FormEvent) {
    event.preventDefault()
    const message = validateForm(q)
    if (message) return setError(message)
    setBusy(true)
    setError('')
    try {
      const body = toExerciseInput(q, lesson.id)
      let id = initial?.id
      if (initial) {
        await api.admin.updateExercise(initial.id, {
          prompt_text: body.prompt_text, question_payload: body.question_payload, answer_key: body.answer_key,
          explanation: body.explanation, cognitive_level: body.cognitive_level,
        })
      } else {
        id = (await api.admin.createExercise(body)).id
      }
      if (id && q.hints.every((h) => h.trim())) await api.admin.replaceHints(id, q.hints.map((h) => h.trim()) as [string, string, string])
      await onSaved()
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Modal eyebrow={lesson.title} title={initial ? 'Sửa câu hỏi' : 'Thêm câu hỏi'} onClose={cancel} size="max-w-6xl">
      <form onSubmit={submit} className="grid gap-5">
        <div>
          <p className="mb-2 text-sm font-bold text-[#526987]">Dạng câu hỏi {initial && <span className="font-semibold text-[#91A2BA]">· không đổi được sau khi tạo</span>}</p>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {(Object.keys(TYPES) as ExerciseQuestionType[]).map((type) => (
              <button key={type} type="button" disabled={!!initial && type !== q.type} onClick={() => set('type', type)} aria-pressed={q.type === type}
                className={`flex items-center gap-2 rounded-xl border-2 px-3 py-2.5 text-left text-sm font-bold transition disabled:opacity-40 ${q.type === type ? 'border-[#2465DE] bg-[#EAF2FF] text-[#193456]' : 'border-[#E0EAF8] text-[#526987] hover:border-[#B9CEF0]'}`}>
                <span className="text-lg">{TYPES[type].icon}</span>{TYPES[type].label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <label className="grid gap-2 text-sm font-bold text-[#526987]">
            Mức độ
            <select value={q.level} onChange={(event) => set('level', event.target.value as CognitiveLevel)} className={input}>
              {(Object.keys(LEVELS) as CognitiveLevel[]).map((level) => <option key={level} value={level}>{LEVELS[level]}</option>)}
            </select>
          </label>
          <label className="grid gap-2 text-sm font-bold text-[#526987]">
            Kiến thức chính {initial && <span className="font-semibold text-[#91A2BA]">(chỉ chọn được khi tạo câu)</span>}
            <select value={q.knowledgeUnitId} disabled={!!initial} onChange={(event) => set('knowledgeUnitId', event.target.value)} className={`${input} disabled:bg-[#F1F5FC]`}>
              <option value="">{units.length ? '— Chọn kiến thức —' : 'Lớp này chưa có đơn vị kiến thức'}</option>
              {units.map((unit) => <option key={unit.id} value={unit.id}>{unit.code} · {unit.title}</option>)}
            </select>
          </label>
        </div>

        <div className="grid gap-2">
          <p className="text-sm font-bold text-[#526987]">{q.type === 'scenario' ? 'Tình huống và câu hỏi' : 'Đề bài'} <span className="font-semibold text-[#91A2BA]">· có thể chèn ảnh, chữ đậm, khung mẹo…</span></p>
          <LessonContentEditor compact value={q.prompt} onChange={(value) => set('prompt', value)} placeholder={q.type === 'scenario' ? 'Mô tả tình huống, rồi đặt câu hỏi cho học sinh...' : 'Ví dụ: Bộ phận nào dùng để gõ chữ vào máy tính?'} />
        </div>

        <Section title="Đáp án">
          {usesOptions(q.type) && <>
            <p className="text-sm text-[#5A7192]">Bấm vòng tròn để đánh dấu <b>đáp án đúng</b>.{q.type === 'image' && ' Mỗi lựa chọn có thể là emoji, chữ hoặc link ảnh.'}</p>
            <ListEditor values={q.options} min={2}
              onChange={(options) => setQ((current) => ({ ...current, options, correct: Math.min(current.correct, options.length - 1) }))}
              placeholder={(i) => `Lựa chọn ${String.fromCharCode(65 + i)}`}
              renderLead={(i) => (
                <button type="button" onClick={() => set('correct', i)} aria-pressed={q.correct === i} aria-label={`Chọn ${String.fromCharCode(65 + i)} là đáp án đúng`}
                  className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full border-2 text-sm font-black transition ${q.correct === i ? 'border-emerald-500 bg-emerald-500 text-white' : 'border-[#D8E5F7] text-[#526987] hover:border-emerald-400'}`}>
                  {q.correct === i ? '✓' : String.fromCharCode(65 + i)}
                </button>
              )} />
          </>}
          {q.type === 'true_false' && (
            <div className="flex gap-3">
              {[true, false].map((value) => (
                <button key={String(value)} type="button" onClick={() => set('truth', value)} aria-pressed={q.truth === value}
                  className={`flex-1 rounded-2xl border-2 px-4 py-4 text-lg font-black transition ${q.truth === value ? (value ? 'border-emerald-500 bg-emerald-50 text-emerald-700' : 'border-red-400 bg-red-50 text-red-600') : 'border-[#E0EAF8] text-[#526987]'}`}>
                  {value ? '✅ Đúng' : '❌ Sai'}
                </button>
              ))}
            </div>
          )}
          {q.type === 'fill_answer' && <>
            <p className="text-sm text-[#5A7192]">Học sinh gõ đúng đáp án này là được tính đúng (không phân biệt hoa / thường, bỏ khoảng trắng thừa).</p>
            <input value={q.answer} onChange={(event) => set('answer', event.target.value)} placeholder="Đáp án đúng" aria-label="Đáp án đúng" className={input} />
          </>}
          {usesItems(q.type) && <>
            <p className="text-sm text-[#5A7192]">Nhập các {q.type === 'drag_drop' ? 'thẻ' : 'bước'} <b>theo đúng thứ tự</b>. Khi học sinh làm bài, thứ tự sẽ bị xáo trộn.</p>
            <ListEditor values={q.items} min={2} ordered onChange={(items) => set('items', items)} placeholder={(i) => `${q.type === 'drag_drop' ? 'Thẻ' : 'Bước'} ${i + 1}`}
              renderLead={(i) => <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-sky-50 font-black text-sky-700">{i + 1}</span>} />
          </>}
          {q.type === 'matching' && <>
            <p className="text-sm text-[#5A7192]">Mỗi dòng là một cặp nối đúng: bên trái ↔ bên phải. Cột phải sẽ bị xáo khi học sinh làm bài.</p>
            {q.pairs.map((pair, index) => (
              <div key={index} className="flex items-center gap-2">
                <input value={pair.left} onChange={(event) => set('pairs', q.pairs.map((p, i) => (i === index ? { ...p, left: event.target.value } : p)))} placeholder="Bên trái" aria-label={`Cặp ${index + 1} bên trái`} className={smallInput} />
                <span className="font-black text-[#91A2BA]">↔</span>
                <input value={pair.right} onChange={(event) => set('pairs', q.pairs.map((p, i) => (i === index ? { ...p, right: event.target.value } : p)))} placeholder="Bên phải" aria-label={`Cặp ${index + 1} bên phải`} className={smallInput} />
                <button type="button" onClick={() => set('pairs', q.pairs.filter((_, i) => i !== index))} disabled={q.pairs.length <= 2} aria-label="Xóa cặp" className={`${iconBtn} hover:text-red-600`}>✕</button>
              </div>
            ))}
            <button type="button" onClick={() => set('pairs', [...q.pairs, { left: '', right: '' }])} className="justify-self-start rounded-xl border-2 border-dashed border-[#D8E5F7] px-4 py-2 text-sm font-extrabold text-[#2465DE] transition hover:border-[#2465DE] hover:bg-[#F4F8FF]">+ Thêm cặp</button>
          </>}
        </Section>

        <div className="grid gap-5 lg:grid-cols-2">
          <Section title="💬 Giải thích (hiện sau khi trả lời)">
            <textarea rows={4} maxLength={4000} value={q.explanation} onChange={(event) => set('explanation', event.target.value)} placeholder="Vì sao đáp án này đúng?" className={`${input} resize-y`} />
          </Section>
          <Section title="🪜 Gợi ý 3 cấp (từ nhẹ đến rõ)">
            {initial && <p className="text-sm text-[#5A7192]">Máy chủ chưa cho đọc lại gợi ý đã lưu. Để trống cả 3 ô = giữ nguyên; nhập đủ 3 ô = thay mới.</p>}
            {q.hints.map((hint, index) => (
              <div key={index} className="flex items-center gap-2">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-amber-50 font-black text-amber-700">{index + 1}</span>
                <input value={hint} maxLength={4000} onChange={(event) => set('hints', q.hints.map((h, i) => (i === index ? event.target.value : h)) as QuestionForm['hints'])} placeholder={['Gợi ý nhẹ', 'Gợi ý rõ hơn', 'Gần như chỉ ra đáp án'][index]} aria-label={`Gợi ý cấp ${index + 1}`} className={smallInput} />
              </div>
            ))}
          </Section>
        </div>

        <p className="rounded-xl bg-[#F7FAFF] px-4 py-3 text-sm font-semibold text-[#5A7192]">
          Câu mới và câu vừa sửa nội dung đều về <b>Bản nháp</b>. Để học sinh luyện được, câu cần: kiến thức chính, đủ 3 gợi ý, giải thích — rồi bấm <b>Duyệt</b>.
        </p>
        {error && <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm font-bold text-red-600">{error}</p>}
        <div className="flex flex-col-reverse justify-end gap-3 sm:flex-row">
          <button type="button" onClick={cancel} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#526987] transition hover:bg-[#F7F9FE]">Hủy</button>
          <button type="submit" disabled={busy} className="rounded-xl bg-[#2465DE] px-6 py-3 font-extrabold text-white transition hover:bg-blue-700 disabled:opacity-50">{busy ? 'Đang lưu…' : 'Lưu câu hỏi'}</button>
        </div>
      </form>
    </Modal>
  )
}

/* ---------- Xem câu hỏi ---------- */

function QuestionView({ row, index, onEdit, onClose }: { row: AdminExercise; index: number; onEdit: (() => void) | null; onClose: () => void }) {
  const form = fromExercise(row)
  const type = TYPES[row.question_type]
  return (
    <Modal eyebrow={`${type.icon} ${type.label}${row.cognitive_level ? ` · ${LEVELS[row.cognitive_level]}` : ''}`} title={`Câu ${index + 1}`} onClose={onClose} size="max-w-3xl">
      <div className="grid max-h-[65vh] gap-5 overflow-y-auto pr-1">
        <section className="rounded-2xl border border-[#E0EAF8] p-5"><LessonContent content={row.prompt_text} /></section>
        <section>
          <h3 className="mb-2 text-base font-black text-[#193456]">Đáp án</h3>
          {!form ? (
            <>
              <ul className="flex flex-wrap gap-2">{rawChoices(row).map((text, i) => <li key={i} className="rounded-xl bg-[#F7F9FE] px-3 py-2 font-semibold text-[#193456]">{text}</li>)}</ul>
              <p className="mt-2 text-sm text-[#5A7192]">{isWorkbookRow(row) ? 'Câu lấy từ vở bài tập, đáp án chấm theo lời giải nguồn.' : 'Định dạng câu này chưa hiển thị được trên trang.'}</p>
            </>
          ) : usesOptions(form.type) ? (
            <ul className="grid gap-2">
              {form.options.map((option, i) => (
                <li key={i} className={`flex items-center gap-3 rounded-2xl border-2 p-3 ${i === form.correct ? 'border-emerald-400 bg-emerald-50' : 'border-[#E0EAF8]'}`}>
                  <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-black ${i === form.correct ? 'bg-emerald-500 text-white' : 'bg-[#F1F5FC] text-[#526987]'}`}>{i === form.correct ? '✓' : String.fromCharCode(65 + i)}</span>
                  <span className="font-bold text-[#193456]">{option}</span>
                </li>
              ))}
            </ul>
          ) : form.type === 'true_false' ? (
            <p className={`inline-block rounded-2xl px-5 py-3 text-lg font-black ${form.truth ? 'bg-emerald-50 text-emerald-700' : 'bg-red-50 text-red-600'}`}>{form.truth ? '✅ Đúng' : '❌ Sai'}</p>
          ) : form.type === 'fill_answer' ? (
            <span className="rounded-xl bg-emerald-50 px-4 py-2 font-bold text-emerald-700">{form.answer}</span>
          ) : usesItems(form.type) ? (
            <ol className="grid gap-2">{form.items.map((item, i) => <li key={i} className="flex items-center gap-3 rounded-2xl bg-[#F9FBFF] p-3"><span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-sky-100 font-black text-sky-700">{i + 1}</span><span className="font-bold text-[#193456]">{item}</span></li>)}</ol>
          ) : (
            <ul className="grid gap-2">{form.pairs.map((pair, i) => <li key={i} className="grid grid-cols-[1fr_auto_1fr] items-center gap-3 rounded-2xl bg-[#F9FBFF] p-3 font-bold text-[#193456]"><span>{pair.left}</span><span className="text-violet-500">↔</span><span>{pair.right}</span></li>)}</ul>
          )}
        </section>
        {row.explanation && (
          <section className="rounded-2xl bg-[#EAF2FF] p-4">
            <h3 className="font-black text-[#2465DE]">💬 Giải thích</h3>
            <p className="mt-1 whitespace-pre-line text-base text-[#193456]">{row.explanation}</p>
          </section>
        )}
      </div>
      {onEdit && <div className="mt-6 flex justify-end"><button type="button" onClick={onEdit} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#2465DE] transition hover:bg-[#F4F8FF]">Sửa câu hỏi</button></div>}
    </Modal>
  )
}

/* ---------- Gắn kiến thức cho câu vở bài tập ---------- */

function WorkbookKnowledge({ lesson, units }: { lesson: LessonCatalogItem; units: AdminKnowledgeUnit[] }) {
  const [rows, setRows] = useState<AdminWorkbookQuestion[] | null>(null)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    api.admin.workbookQuestions(controller.signal)
      .then((all) => { if (!controller.signal.aborted) setRows(all.filter((q) => q.grade_level === lesson.grade_level && q.series_code === lesson.series_code && q.lesson_code === lesson.code)) })
      .catch((cause) => { if (!controller.signal.aborted) setError(errorMessage(cause)) })
    return () => controller.abort()
  }, [lesson])

  async function save(question: AdminWorkbookQuestion, unitId: string) {
    setBusyId(question.id)
    setError('')
    try {
      if (unitId) await api.admin.mapWorkbookKnowledge(question.id, unitId)
      else await api.admin.unmapWorkbookKnowledge(question.id)
      setRows((list) => list?.map((q) => (q.id === question.id ? { ...q, knowledge_unit_id: unitId || null } : q)) ?? null)
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setBusyId('')
    }
  }

  if (!rows?.length && !error) return null
  return (
    <section className="mt-6 rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
      <h2 className="text-xl font-black text-[#193456]">📒 Gắn kiến thức cho câu vở bài tập</h2>
      <p className="mt-1 text-sm font-semibold text-[#5A7192]">Gắn mỗi câu (được chấm tự động) với một kiến thức để tính điểm yếu cho học sinh ở trang Ôn luyện.</p>
      {error && <p role="alert" className="mt-3 rounded-xl bg-red-50 px-4 py-3 text-sm font-bold text-red-600">{error}</p>}
      <ul className="mt-4 grid gap-3">
        {rows?.map((question) => (
          <li key={question.id} className="flex flex-col gap-3 rounded-2xl border border-[#E0EAF8] p-4 sm:flex-row sm:items-center">
            <div className="min-w-0 flex-1">
              <p className="font-bold text-[#193456]">{question.title}</p>
              <p className="line-clamp-1 text-sm text-[#5A7192]">{plainText(question.prompt)}</p>
            </div>
            <select value={question.knowledge_unit_id ?? ''} disabled={busyId === question.id} onChange={(event) => void save(question, event.target.value)} aria-label={`Kiến thức cho ${question.title}`} className="rounded-xl border border-[#D8E5F7] bg-white px-3 py-2.5 text-sm font-semibold text-[#193456] outline-none focus:border-[#2465DE] sm:w-72">
              <option value="">— Chưa gắn —</option>
              {units.map((unit) => <option key={unit.id} value={unit.id}>{unit.code} · {unit.title}</option>)}
            </select>
          </li>
        ))}
      </ul>
    </section>
  )
}

/* ---------- Bước 4: câu hỏi của một bài ---------- */

type Dialog = { kind: 'form'; row: AdminExercise | null } | { kind: 'view'; row: AdminExercise } | null

function LessonQuestions({ lesson, subtitle, onBack }: { lesson: LessonCatalogItem; subtitle: string; onBack: () => void }) {
  const [rows, setRows] = useState<AdminExercise[] | null>(null)
  const [units, setUnits] = useState<AdminKnowledgeUnit[]>([])
  const [loadError, setLoadError] = useState('')
  const [actionError, setActionError] = useState('')
  const [dialog, setDialog] = useState<Dialog>(null)
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState<ExerciseQuestionType | 'all'>('all')
  const [showHidden, setShowHidden] = useState(false)

  const fetchRows = useCallback(() => api.admin.exercises(lesson.id), [lesson.id])
  const reload = useCallback(async () => { setRows(await fetchRows()) }, [fetchRows])

  useEffect(() => {
    let alive = true
    fetchRows().then((result) => { if (alive) setRows(result) }).catch((cause) => { if (alive) setLoadError(errorMessage(cause)) })
    api.admin.knowledgeUnits(lesson.grade_level).then((result) => { if (alive) setUnits(result) }).catch(() => { /* Không có danh sách thì ô chọn kiến thức để trống. */ })
    return () => { alive = false }
  }, [fetchRows, lesson.grade_level])

  async function act(action: () => Promise<unknown>, confirmText?: string) {
    if (confirmText && !window.confirm(confirmText)) return
    setActionError('')
    try { await action(); await reload() } catch (cause) { setActionError(errorMessage(cause)) }
  }

  if (loadError) return <div role="alert" className="rounded-3xl bg-red-50 p-8 text-center font-semibold text-red-600">{loadError}</div>
  if (!rows) return <div className="grid gap-4">{[0, 1, 2].map((i) => <div key={i} className="h-24 animate-pulse rounded-3xl bg-white" />)}</div>

  const active = rows.filter((row) => row.is_active)
  const keyword = search.trim().toLocaleLowerCase('vi')
  const visible = rows.filter((row) => (showHidden || row.is_active) && (typeFilter === 'all' || row.question_type === typeFilter) && (!keyword || plainText(row.prompt_text).toLocaleLowerCase('vi').includes(keyword)))
  const usedTypes = [...new Set(rows.map((row) => row.question_type))]
  const stats = [
    { label: 'Câu hỏi', value: active.length, icon: '❓' },
    { label: 'Đã duyệt', value: active.filter((row) => row.review_status === 'approved').length, icon: '✅' },
    { label: 'Luyện được với Tí Bot', value: active.filter((row) => row.review_status === 'approved' && row.is_reusable).length, icon: '🤖' },
  ]

  return (
    <>
      <PageHeader icon="❓" iconBg="bg-[#EAF2FF]" title={lesson.title} subtitle={subtitle} back="← Danh sách bài học" onBack={onBack} />
      {actionError && <p role="alert" className="mb-4 rounded-2xl bg-red-50 px-4 py-3 font-semibold text-red-600">{actionError}</p>}

      <div className="mb-6 grid grid-cols-3 gap-4">
        {stats.map((stat) => (
          <div key={stat.label} className="flex items-center gap-3 rounded-3xl border border-[#D8E5F7] bg-white p-4 shadow-sm">
            <div className="hidden h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#EAF2FF] text-2xl sm:flex">{stat.icon}</div>
            <div><p className="text-sm font-bold text-[#5A7192]">{stat.label}</p><p className="text-2xl font-black text-[#193456]">{stat.value}</p></div>
          </div>
        ))}
      </div>

      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
        <div className="mb-6 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Lọc theo dạng câu hỏi">
            {(['all', ...usedTypes] as const).map((type) => (
              <button key={type} type="button" onClick={() => setTypeFilter(type)} aria-pressed={typeFilter === type}
                className={`rounded-full px-4 py-2 text-sm font-bold transition ${typeFilter === type ? 'bg-[#2465DE] text-white' : 'bg-[#F1F5FC] text-[#526987] hover:bg-[#E4ECF8]'}`}>
                {type === 'all' ? 'Tất cả dạng' : `${TYPES[type].icon} ${TYPES[type].label}`}
              </button>
            ))}
            <label className="ml-2 flex items-center gap-2 text-sm font-bold text-[#526987]"><input type="checkbox" checked={showHidden} onChange={(e) => setShowHidden(e.target.checked)} /> Hiện câu đã xóa</label>
          </div>
          <div className="flex flex-col gap-3 sm:flex-row">
            <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Tìm câu hỏi..." aria-label="Tìm câu hỏi" className={searchBox} />
            <button type="button" onClick={() => setDialog({ kind: 'form', row: null })} className={primaryBtn}>+ Thêm câu hỏi</button>
          </div>
        </div>

        {visible.length === 0 ? (
          <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192]">{rows.length ? 'Không tìm thấy câu hỏi.' : 'Bài này chưa có câu hỏi. Bấm "+ Thêm câu hỏi" để bắt đầu.'}</div>
        ) : (
          <ul className="grid gap-3">
            {visible.map((row) => {
              const index = rows.indexOf(row)
              const type = TYPES[row.question_type]
              const editable = !!fromExercise(row) && row.is_active
              const review = REVIEW_LABEL[row.review_status]
              return (
                <li key={row.id} className={`flex flex-wrap items-center gap-4 rounded-2xl border p-4 transition hover:shadow-md sm:p-5 ${row.is_active ? 'border-[#E0EAF8]' : 'border-dashed border-slate-300 bg-[#FAFBFE] opacity-70'}`}>
                  <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#EAF2FF] text-lg font-black text-[#2465DE]">{index + 1}</span>
                  <div className="min-w-0 flex-1">
                    <p className="line-clamp-2 text-base font-bold text-[#193456]">{plainText(row.prompt_text)}</p>
                    <div className="mt-2 flex flex-wrap gap-2 text-xs font-extrabold">
                      <span className={`rounded-full px-2.5 py-1 ${type.color}`}>{type.icon} {type.label}</span>
                      {row.cognitive_level && <span className="rounded-full bg-[#F1F5FC] px-2.5 py-1 text-[#526987]">{LEVELS[row.cognitive_level]}</span>}
                      <span className={`rounded-full px-2.5 py-1 ${review.color}`}>{review.label}</span>
                      {isWorkbookRow(row) && <span className="rounded-full bg-[#E7F5ED] px-2.5 py-1 text-emerald-700">📒 Vở bài tập</span>}
                    </div>
                  </div>
                  <div className="flex shrink-0 flex-wrap gap-2">
                    <button type="button" onClick={() => setDialog({ kind: 'view', row })} className="rounded-xl bg-[#2465DE] px-4 py-2 text-sm font-bold text-white transition hover:bg-blue-700">Xem</button>
                    {editable && <button type="button" onClick={() => setDialog({ kind: 'form', row })} className="rounded-xl border border-[#D8E5F7] px-4 py-2 text-sm font-bold text-[#2465DE] transition hover:bg-[#F4F8FF]">Sửa</button>}
                    {editable && row.review_status !== 'approved' && (
                      <button type="button" onClick={() => void act(() => api.admin.updateExercise(row.id, { review_status: 'approved' }))} className="rounded-xl border border-emerald-200 px-4 py-2 text-sm font-bold text-emerald-700 transition hover:bg-emerald-50">Duyệt</button>
                    )}
                    {row.is_active && !isWorkbookRow(row) && (
                      <button type="button" onClick={() => void act(() => api.admin.deleteExercise(row.id), 'Xóa câu hỏi này? Câu sẽ bị ẩn và đánh dấu "Đã loại".')} className="rounded-xl border border-red-200 px-4 py-2 text-sm font-bold text-red-600 transition hover:bg-red-50">Xóa</button>
                    )}
                  </div>
                </li>
              )
            })}
          </ul>
        )}
        <p className="mt-5 text-sm font-semibold text-[#91A2BA]">💡 Tí Bot chỉ dùng câu <b>Đã duyệt</b> cho phần luyện tập; mỗi bài cần ít nhất 3 câu Nhận biết, 3 Thông hiểu, 2 Vận dụng.</p>
      </section>

      <WorkbookKnowledge lesson={lesson} units={units} />

      {dialog?.kind === 'form' && <QuestionFormModal lesson={lesson} initial={dialog.row} units={units} onCancel={() => setDialog(null)} onSaved={async () => { await reload(); setDialog(null) }} />}
      {dialog?.kind === 'view' && (
        <QuestionView row={dialog.row} index={rows.indexOf(dialog.row)} onClose={() => setDialog(null)}
          onEdit={fromExercise(dialog.row) && dialog.row.is_active ? () => setDialog({ kind: 'form', row: dialog.row }) : null} />
      )}
    </>
  )
}

/* ---------- Bước 2–3: chủ đề → bài học của một lớp ---------- */

function GradeBrowser({ grade, topicKey, lessonId, go }: { grade: number; topicKey: string | null; lessonId: string | null; go: (next: { topic?: string; lesson?: string }) => void }) {
  const option = GRADE_OPTIONS.find((item) => item.id === grade)
  const { lessons, loading, error, retry } = useGradeLessons(grade)
  const [search, setSearch] = useState('')

  if (loading) return <div className="grid gap-4">{[0, 1, 2].map((i) => <div key={i} className="h-28 animate-pulse rounded-3xl bg-white" />)}</div>
  if (error) return <div role="alert" className="rounded-3xl bg-red-50 p-8 text-center font-semibold text-red-600">{error} <button type="button" onClick={retry} className="ml-2 font-extrabold underline">Thử lại</button></div>

  const topics = groupTopics(lessons)
  const topicIndex = topics.findIndex((topic) => `${topic.seriesCode}:${topic.code}` === topicKey)
  const topic = topicIndex >= 0 ? topics[topicIndex] : null
  const lesson = topic?.lessons.find((item) => item.id === lessonId) ?? null
  const keyword = search.trim().toLocaleLowerCase('vi')

  if (topic && lesson) return <LessonQuestions key={lesson.id} lesson={lesson} subtitle={`Lớp ${grade} · ${topic.title}`} onBack={() => go({ topic: topicKey ?? undefined })} />

  if (topic) {
    const theme = TOPIC_THEMES[topicIndex % TOPIC_THEMES.length]
    const list = topic.lessons.filter((item) => !keyword || item.title.toLocaleLowerCase('vi').includes(keyword))
    return (
      <>
        <PageHeader icon={theme.icon} iconBg={theme.theme} title={topic.title} subtitle={`Lớp ${grade} · ${topic.lessons[0]?.series_name ?? ''} · Chọn bài để quản lý câu hỏi`} back="← Danh sách chủ đề" onBack={() => { setSearch(''); go({}) }} />
        <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
          <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <h2 className="text-xl font-black text-[#193456] sm:text-2xl">Bài học</h2>
            <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Tìm bài học..." aria-label="Tìm bài học" className={searchBox} />
          </div>
          {list.length === 0 ? <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192]">Không tìm thấy bài học.</div> : (
            <ul className="grid gap-3">
              {list.map((item) => (
                <li key={item.id}>
                  <button type="button" onClick={() => { setSearch(''); go({ topic: topicKey ?? undefined, lesson: item.id }) }} className="flex w-full items-center gap-4 rounded-2xl border border-[#E0EAF8] p-4 text-left transition hover:-translate-y-0.5 hover:shadow-md sm:p-5">
                    <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#EAF2FF] text-lg font-black text-[#2465DE]">{item.lesson_number ?? '•'}</span>
                    <span className="min-w-0 flex-1 text-lg font-black text-[#193456]">{item.title}</span>
                    <span aria-hidden="true" className="text-xl text-[#91A2BA]">→</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      </>
    )
  }

  const list = topics.filter((item) => !keyword || item.title.toLocaleLowerCase('vi').includes(keyword))
  return (
    <>
      <PageHeader icon={option?.icon ?? '📘'} iconBg={option?.color ?? 'bg-[#EAF2FF]'} title={`Câu hỏi Lớp ${grade}`} subtitle="Chọn chủ đề, rồi chọn bài để quản lý câu hỏi" back="← Danh sách lớp" onBack={() => go({ topic: '__grades__' })} />
      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
        <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <h2 className="text-xl font-black text-[#193456] sm:text-2xl">Chủ đề</h2>
          <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Tìm chủ đề..." aria-label="Tìm chủ đề" className={searchBox} />
        </div>
        {list.length === 0 ? <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192]">{topics.length ? 'Không tìm thấy chủ đề.' : `Lớp ${grade} chưa có chủ đề.`}</div> : (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {list.map((item) => {
              const theme = TOPIC_THEMES[topics.indexOf(item) % TOPIC_THEMES.length]
              return (
                <article key={`${item.seriesCode}:${item.code}`} className="flex flex-col rounded-3xl border border-[#E0EAF8] p-5 transition hover:-translate-y-0.5 hover:shadow-md sm:p-6">
                  <div className={`flex h-16 w-16 items-center justify-center rounded-2xl text-3xl ${theme.theme}`}>{theme.icon}</div>
                  <h3 className="mt-4 flex-1 text-lg font-black leading-7 text-[#193456] sm:text-xl">{item.title}</h3>
                  <div className="mt-3 flex flex-wrap gap-2 text-sm font-bold text-[#526987]">
                    <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">{item.lessons[0]?.series_name}</span>
                    <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">{item.lessons.length} bài</span>
                  </div>
                  <button type="button" onClick={() => { setSearch(''); go({ topic: `${item.seriesCode}:${item.code}` }) }} className="mt-5 rounded-xl bg-[#2465DE] px-4 py-3 font-extrabold text-white transition hover:bg-blue-700">Xem bài học →</button>
                </article>
              )
            })}
          </div>
        )}
      </section>
    </>
  )
}

export default function QuestionManager() {
  const [params, setParams] = useSearchParams()
  const gradeParam = params.get('grade')
  const grade = isSupportedGrade(gradeParam) ? Number(gradeParam) : null

  function go(next: { topic?: string; lesson?: string }) {
    if (!grade || next.topic === '__grades__') return setParams({})
    const query: Record<string, string> = { grade: String(grade) }
    if (next.topic) query.topic = next.topic
    if (next.lesson) query.lesson = next.lesson
    setParams(query)
  }

  return (
    <div className="min-h-screen w-full bg-[#F3F7FE] px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
      {grade ? <GradeBrowser key={grade} grade={grade} topicKey={params.get('topic')} lessonId={params.get('lesson')} go={go} /> : (
        <>
          <header className="mb-7">
            <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">Quản lý câu hỏi</h1>
            <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-lg">Chọn lớp → chủ đề → bài học để soạn và duyệt câu hỏi luyện tập.</p>
          </header>
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-3">
            {GRADE_OPTIONS.map((option) => <AdminGradeCard key={option.id} option={option} action="Xem chủ đề →" onOpen={() => setParams({ grade: String(option.id) })} />)}
          </div>
        </>
      )}
    </div>
  )
}
