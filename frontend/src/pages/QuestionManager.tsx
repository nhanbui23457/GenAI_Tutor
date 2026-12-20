import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { useSearchParams } from 'react-router-dom'
import AdminGradeCard from '../components/admin/AdminGradeCard'
import LessonContentEditor from '../components/admin/LessonContentEditor'
import LessonContent from '../components/LessonContent'
import { api, apiUrl, errorMessage, type AdminExercise, type AdminKnowledgeUnit, type AdminWorkbookQuestion, type CognitiveLevel, type ExerciseQuestionType, type LessonCatalogItem, type WorkbookSourceEdit, type WorkbookSourceRule } from '../lib/api'
import { REVIEW_LABEL, blankForm, fromExercise, isImageChoice, isWorkbookRow, rawChoices, toExerciseInput, usesItems, usesOptions, validateForm, type QuestionForm } from '../lib/exerciseForm'
import { uploadLessonImage } from '../lib/upload'
import { GRADE_OPTIONS, isSupportedGrade } from '../lib/grades'
import { TOPIC_THEMES, groupTopics, useGradeLessons } from '../lib/useGradeLessons'

/*
 * Quản lý câu hỏi: Lớp → Chủ đề → Bài học → Câu hỏi của bài. Dữ liệu và thay đổi qua API quản trị:
 * GET /admin/lessons/:id/exercises, POST/PATCH/DELETE /admin/exercises, PUT /admin/exercises/:id/hints,
 * POST/PATCH/DELETE /admin/workbook/questions; gắn kiến thức: /admin/workbook/questions/:id/knowledge.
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
/** Số câu mỗi mức một lượt luyện với Tí Bot cần (backend: database_practice.REQUIRED). */
const PRACTICE_REQUIRED: Record<CognitiveLevel, number> = { recognition: 3, understanding: 3, application: 2 }
/** Câu Tí Bot dùng được: đã duyệt, có mức độ và có giải thích (backend bỏ qua câu thiếu giải thích). */
const usableForPractice = (row: AdminExercise) =>
  row.is_active && row.review_status === 'approved' && row.is_reusable && row.auto_gradable !== false
  && !!row.cognitive_level && !!row.explanation?.trim()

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

function ListEditor({ values, onChange, placeholder, min = 1, ordered = false, renderLead, renderTail }: {
  values: string[]; onChange: (values: string[]) => void; placeholder: (index: number) => string
  min?: number; ordered?: boolean; renderLead?: (index: number) => ReactNode; renderTail?: (index: number) => ReactNode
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
          {renderTail?.(index)}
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

function QuestionFormModal({ lesson, initial, units, onSaved, onCancel, kind = 'practice' }: {
  lesson: LessonCatalogItem; initial: AdminExercise | null; units: AdminKnowledgeUnit[]
  onSaved: () => Promise<void>; onCancel: () => void; kind?: 'practice' | 'workbook'
}) {
  const [start, setStart] = useState<QuestionForm>(() => initial ? (fromExercise(initial) ?? blankForm()) : blankForm())
  const [q, setQ] = useState<QuestionForm>(start)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [uploadingOption, setUploadingOption] = useState<number | null>(null)
  // Sửa câu luyện tập: tải 3 gợi ý đã lưu để điền sẵn vào form.
  const [hintsState, setHintsState] = useState<'idle' | 'loading' | 'failed'>(initial && kind === 'practice' ? 'loading' : 'idle')
  const set = <K extends keyof QuestionForm>(key: K, value: QuestionForm[K]) => { setQ((current) => ({ ...current, [key]: value })); setError('') }
  const dirty = JSON.stringify(q) !== JSON.stringify(start)

  useEffect(() => {
    if (!initial || kind !== 'practice') return
    let alive = true
    api.admin.hints(initial.id)
      .then(({ hints }) => {
        if (!alive) return
        if (hints.length === 3) {
          const saved = hints as QuestionForm['hints']
          setStart((current) => ({ ...current, hints: saved }))
          // Chỉ điền khi admin chưa gõ gì vào ô gợi ý.
          setQ((current) => (current.hints.every((h) => !h) ? { ...current, hints: saved } : current))
        }
        setHintsState('idle')
      })
      .catch(() => { if (alive) setHintsState('failed') })
    return () => { alive = false }
  }, [initial, kind])
  const cancel = () => { if (!dirty || window.confirm('Bỏ các thay đổi chưa lưu?')) onCancel() }

  async function uploadOption(index: number, file: File) {
    setUploadingOption(index)
    setError('')
    try {
      const { url } = await uploadLessonImage(file)
      setQ((current) => ({ ...current, options: current.options.map((value, i) => i === index ? url : value) }))
    } catch (cause) { setError(errorMessage(cause)) }
    finally { setUploadingOption(null) }
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    const message = validateForm(q)
    if (message) return setError(message)
    if (uploadingOption !== null) return setError('Hãy chờ ảnh tải xong trước khi lưu.')
    if (kind === 'workbook' && !q.explanation.trim()) return setError('Hãy nhập giải thích để học sinh xem sau khi trả lời.')
    setBusy(true)
    setError('')
    try {
      const body = toExerciseInput(q, lesson.id)
      let id = initial?.id
      if (initial && kind === 'workbook') {
        await api.admin.updateWorkbookQuestion(initial.id, {
          prompt_text: body.prompt_text, question_payload: body.question_payload, answer_key: body.answer_key,
          explanation: body.explanation, cognitive_level: body.cognitive_level,
        })
      } else if (initial) {
        await api.admin.updateExercise(initial.id, {
          prompt_text: body.prompt_text, question_payload: body.question_payload, answer_key: body.answer_key,
          explanation: body.explanation, cognitive_level: body.cognitive_level,
          primary_knowledge_unit_id: body.primary_knowledge_unit_id,
        })
      } else {
        id = (await (kind === 'workbook' ? api.admin.createWorkbookQuestion(body) : api.admin.createExercise(body))).id
      }
      const hintsChanged = JSON.stringify(q.hints.map((h) => h.trim())) !== JSON.stringify(start.hints.map((h) => h.trim()))
      if (kind === 'practice' && id && q.hints.every((h) => h.trim()) && (!initial || hintsChanged)) await api.admin.replaceHints(id, q.hints.map((h) => h.trim()) as [string, string, string])
      await onSaved()
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Modal eyebrow={`${lesson.title} · ${kind === 'workbook' ? 'Vở bài tập' : 'Luyện tập'}`} title={initial ? 'Sửa câu hỏi' : 'Thêm câu hỏi'} onClose={cancel} size="max-w-6xl">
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
          {kind === 'practice' && <label className="grid gap-2 text-sm font-bold text-[#526987]">
            Kiến thức chính
            <select value={q.knowledgeUnitId} onChange={(event) => set('knowledgeUnitId', event.target.value)} className={input}>
              <option value="">{units.length ? '— Chọn kiến thức —' : 'Lớp này chưa có đơn vị kiến thức'}</option>
              {units.map((unit) => <option key={unit.id} value={unit.id}>{unit.code} · {unit.title}</option>)}
            </select>
          </label>}
        </div>

        <div className="grid gap-2">
          <p className="text-sm font-bold text-[#526987]">{q.type === 'scenario' ? 'Tình huống và câu hỏi' : 'Đề bài'} <span className="font-semibold text-[#91A2BA]">· có thể chèn ảnh, chữ đậm, khung mẹo…</span></p>
          <LessonContentEditor compact visualImagePreview value={q.prompt} onChange={(value) => set('prompt', value)} onUploadImage={async (file) => (await uploadLessonImage(file)).url} placeholder={q.type === 'scenario' ? 'Mô tả tình huống, rồi đặt câu hỏi cho học sinh...' : 'Ví dụ: Bộ phận nào dùng để gõ chữ vào máy tính?'} />
        </div>

        <Section title="Đáp án">
          {usesOptions(q.type) && <>
            <p className="text-sm text-[#5A7192]">Bấm vòng tròn để đánh dấu <b>đáp án đúng</b>.{q.type === 'image' && ' Có thể chọn ảnh từ máy cho từng lựa chọn hoặc nhập emoji, chữ, link ảnh.'}</p>
            <ListEditor values={q.options} min={2}
              onChange={(options) => setQ((current) => ({ ...current, options, correct: Math.min(current.correct, options.length - 1) }))}
              placeholder={(i) => `Lựa chọn ${String.fromCharCode(65 + i)}`}
              renderTail={q.type === 'image' ? (i) => <>
                {isImageChoice(q.options[i] ?? '') && <img src={apiUrl(q.options[i])} alt={`Xem trước lựa chọn ${String.fromCharCode(65 + i)}`} className="h-12 w-12 rounded-lg border border-[#D8E5F7] object-contain" />}
                <label className="shrink-0 cursor-pointer rounded-xl border border-[#D8E5F7] px-3 py-2 text-sm font-bold text-[#2465DE] hover:bg-[#F4F8FF]">
                  {uploadingOption === i ? 'Đang tải…' : 'Chọn ảnh'}
                  <input type="file" accept="image/png,image/jpeg,image/webp" className="sr-only" disabled={uploadingOption !== null || busy} aria-label={`Chọn ảnh cho lựa chọn ${String.fromCharCode(65 + i)}`} onChange={(event) => { const file = event.target.files?.[0]; event.target.value = ''; if (file) void uploadOption(i, file) }} />
                </label>
              </> : undefined}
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
          {kind === 'practice' && <Section title="🪜 Gợi ý 3 cấp (từ nhẹ đến rõ)">
            {hintsState === 'loading' && <p role="status" className="text-sm text-[#5A7192]">Đang tải gợi ý đã lưu…</p>}
            {hintsState === 'failed' && <p role="alert" className="text-sm text-amber-700">Không tải được gợi ý đã lưu. Để trống cả 3 ô = giữ nguyên; nhập đủ 3 ô = thay mới.</p>}
            {q.hints.map((hint, index) => (
              <div key={index} className="flex items-center gap-2">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-amber-50 font-black text-amber-700">{index + 1}</span>
                <input value={hint} maxLength={4000} onChange={(event) => set('hints', q.hints.map((h, i) => (i === index ? event.target.value : h)) as QuestionForm['hints'])} placeholder={['Gợi ý nhẹ', 'Gợi ý rõ hơn', 'Gần như chỉ ra đáp án'][index]} aria-label={`Gợi ý cấp ${index + 1}`} className={smallInput} />
              </div>
            ))}
          </Section>}
        </div>

        <p className="rounded-xl bg-[#F7FAFF] px-4 py-3 text-sm font-semibold text-[#5A7192]">
          {kind === 'workbook' ? 'Câu Vở bài tập được hiển thị ngay cho học sinh sau khi lưu. Cần có đáp án và giải thích để chấm bài.' : <>Câu mới và câu vừa sửa nội dung đều về <b>Bản nháp</b>. Để học sinh luyện được, câu cần: kiến thức chính, đủ 3 gợi ý, giải thích — rồi bấm <b>Duyệt</b>.</>}
        </p>
        {error && <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm font-bold text-red-600">{error}</p>}
        <div className="flex flex-col-reverse justify-end gap-3 sm:flex-row">
          <button type="button" onClick={cancel} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#526987] transition hover:bg-[#F7F9FE]">Hủy</button>
          <button type="submit" disabled={busy || uploadingOption !== null} className="rounded-xl bg-[#2465DE] px-6 py-3 font-extrabold text-white transition hover:bg-blue-700 disabled:opacity-50">{busy ? 'Đang lưu…' : 'Lưu câu hỏi'}</button>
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
                   {form.type === 'image' && isImageChoice(option) ? <img src={apiUrl(option)} alt={`Lựa chọn ${String.fromCharCode(65 + i)}`} className="h-24 w-32 object-contain" /> : <span className="font-bold text-[#193456]">{option}</span>}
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
      .then((all) => { if (!controller.signal.aborted) setRows(all.filter((q) => q.graded && q.grade_level === lesson.grade_level && q.series_code === lesson.series_code && q.lesson_code === lesson.code)) })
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

function PracticeQuestions({ lesson, subtitle, onBack }: { lesson: LessonCatalogItem; subtitle: string; onBack: () => void }) {
  const [rows, setRows] = useState<AdminExercise[] | null>(null)
  const [units, setUnits] = useState<AdminKnowledgeUnit[]>([])
  const [loadError, setLoadError] = useState('')
  const [actionError, setActionError] = useState('')
  const [dialog, setDialog] = useState<Dialog>(null)
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState<ExerciseQuestionType | 'all'>('all')

  const fetchRows = useCallback(() => api.admin.exercises(lesson.id), [lesson.id])
  const reload = useCallback(async () => { setRows((await fetchRows()).filter((row) => row.is_active && !isWorkbookRow(row))) }, [fetchRows])

  useEffect(() => {
    let alive = true
    fetchRows().then((result) => { if (alive) setRows(result.filter((row) => row.is_active && !isWorkbookRow(row))) }).catch((cause) => { if (alive) setLoadError(errorMessage(cause)) })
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
  const visible = rows.filter((row) => (typeFilter === 'all' || row.question_type === typeFilter) && (!keyword || plainText(row.prompt_text).toLocaleLowerCase('vi').includes(keyword)))
  const usedTypes = [...new Set(rows.map((row) => row.question_type))]
  // Đếm như backend (database_practice.available_scopes): học sinh chỉ luyện được khi đủ 3/3/2 câu dùng được.
  const usable = active.filter(usableForPractice)
  const readiness = (Object.keys(PRACTICE_REQUIRED) as CognitiveLevel[]).map((level) => ({
    level, have: usable.filter((row) => row.cognitive_level === level).length, need: PRACTICE_REQUIRED[level],
  }))
  const practiceOpen = readiness.every((item) => item.have >= item.need)
  const missing = readiness.filter((item) => item.have < item.need).map((item) => `${item.need - item.have} câu ${LEVELS[item.level]}`)
  const stats = [
    { label: 'Câu hỏi', value: active.length, icon: '❓' },
    { label: 'Đã duyệt', value: active.filter((row) => row.review_status === 'approved').length, icon: '✅' },
    { label: 'Học sinh luyện với Tí Bot', value: practiceOpen ? 'Đã mở' : 'Chưa mở', icon: '🤖' },
  ]

  return (
    <>
      <PageHeader icon="❓" iconBg="bg-[#EAF2FF]" title={`${lesson.title} · Luyện tập`} subtitle={subtitle} back="← Chọn loại câu hỏi" onBack={onBack} />
      {actionError && <p role="alert" className="mb-4 rounded-2xl bg-red-50 px-4 py-3 font-semibold text-red-600">{actionError}</p>}

      <div className="mb-6 grid grid-cols-3 gap-4">
        {stats.map((stat) => (
          <div key={stat.label} className="flex items-center gap-3 rounded-3xl border border-[#D8E5F7] bg-white p-4 shadow-sm">
            <div className="hidden h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#EAF2FF] text-2xl sm:flex">{stat.icon}</div>
            <div><p className="text-sm font-bold text-[#5A7192]">{stat.label}</p><p className="text-2xl font-black text-[#193456]">{stat.value}</p></div>
          </div>
        ))}
      </div>

      <section aria-label="Điều kiện luyện với Tí Bot" className={`mb-6 rounded-3xl border p-5 shadow-sm ${practiceOpen ? 'border-emerald-200 bg-emerald-50' : 'border-amber-200 bg-amber-50'}`}>
        <p className={`font-bold ${practiceOpen ? 'text-emerald-800' : 'text-amber-900'}`}>
          {practiceOpen
            ? '✅ Đủ câu hỏi: học sinh đã luyện được bài này với Tí Bot.'
            : `🔒 Học sinh chưa luyện được bài này với Tí Bot. Cần thêm ${missing.join(', ')} đã duyệt.`}
        </p>
        <ul className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-3">
          {readiness.map((item) => (
            <li key={item.level} className="rounded-2xl bg-white p-3">
              <div className="flex items-center justify-between text-sm font-bold text-[#193456]">
                <span>{LEVELS[item.level]}</span>
                <span className={item.have >= item.need ? 'text-emerald-700' : 'text-amber-700'}>{item.have}/{item.need}</span>
              </div>
              <div className="mt-2 h-2 overflow-hidden rounded-full bg-[#EEF2F8]" aria-hidden="true">
                <div className={`h-full rounded-full ${item.have >= item.need ? 'bg-emerald-500' : 'bg-amber-400'}`} style={{ width: `${Math.min(100, (item.have / item.need) * 100)}%` }} />
              </div>
            </li>
          ))}
        </ul>
      </section>

      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
        <div className="mb-6 flex min-w-0 flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
          <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Lọc theo dạng câu hỏi">
            {(['all', ...usedTypes] as const).map((type) => (
              <button key={type} type="button" onClick={() => setTypeFilter(type)} aria-pressed={typeFilter === type}
                className={`rounded-full px-4 py-2 text-sm font-bold transition ${typeFilter === type ? 'bg-[#2465DE] text-white' : 'bg-[#F1F5FC] text-[#526987] hover:bg-[#E4ECF8]'}`}>
                {type === 'all' ? 'Tất cả dạng' : `${TYPES[type].icon} ${TYPES[type].label}`}
              </button>
            ))}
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
                      {row.review_status === 'approved' && !usableForPractice(row) && (
                        <span className="rounded-full bg-amber-100 px-2.5 py-1 text-amber-800">⚠️ Tí Bot chưa dùng được: {row.explanation?.trim() ? 'hãy Sửa rồi Duyệt lại' : 'thiếu giải thích'}</span>
                      )}
                    </div>
                  </div>
                  <div className="flex shrink-0 flex-wrap gap-2">
                    <button type="button" onClick={() => setDialog({ kind: 'view', row })} className="rounded-xl bg-[#2465DE] px-4 py-2 text-sm font-bold text-white transition hover:bg-blue-700">Xem</button>
                    {editable && <button type="button" onClick={() => setDialog({ kind: 'form', row })} className="rounded-xl border border-[#D8E5F7] px-4 py-2 text-sm font-bold text-[#2465DE] transition hover:bg-[#F4F8FF]">Sửa</button>}
                    {editable && row.review_status !== 'approved' && (
                      <button type="button" onClick={() => void act(() => api.admin.updateExercise(row.id, { review_status: 'approved' }))} className="rounded-xl border border-emerald-200 px-4 py-2 text-sm font-bold text-emerald-700 transition hover:bg-emerald-50">Duyệt</button>
                    )}
                    {row.is_active && (
                       <button type="button" onClick={() => void act(() => api.admin.deleteExercise(row.id), 'Xóa câu hỏi này? Câu sẽ không còn xuất hiện trong danh sách và học sinh không thể làm.')} className="rounded-xl border border-red-200 px-4 py-2 text-sm font-bold text-red-600 transition hover:bg-red-50">Xóa</button>
                    )}
                  </div>
                </li>
              )
            })}
          </ul>
        )}
        <p className="mt-5 text-sm font-semibold text-[#91A2BA]">💡 Tí Bot chỉ dùng câu <b>Đã duyệt</b> có giải thích. Mỗi lượt luyện gồm 3 câu Nhận biết, 3 Thông hiểu, 2 Vận dụng, nên bài phải có đủ số câu này thì học sinh mới bấm <b>Bắt đầu luyện tập</b> được.</p>
      </section>

      {dialog?.kind === 'form' && <QuestionFormModal lesson={lesson} initial={dialog.row} units={units} onCancel={() => setDialog(null)} onSaved={async () => { await reload(); setDialog(null) }} />}
      {dialog?.kind === 'view' && (
        <QuestionView row={dialog.row} index={rows.indexOf(dialog.row)} onClose={() => setDialog(null)}
          onEdit={fromExercise(dialog.row) && dialog.row.is_active ? () => setDialog({ kind: 'form', row: dialog.row }) : null} />
      )}
    </>
  )
}

/* ---------- Câu Vở bài tập: câu nguồn và câu do admin biên soạn ---------- */

function SourceQuestionEditModal({ question, onCancel, onSaved }: {
  question: AdminWorkbookQuestion; onCancel: () => void; onSaved: () => Promise<void>
}) {
  const [detail, setDetail] = useState<WorkbookSourceEdit | null>(null)
  const [original, setOriginal] = useState<WorkbookSourceEdit | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [drafting, setDrafting] = useState(false)
  const [draftNote, setDraftNote] = useState('')
  useEffect(() => {
    let alive = true
    api.admin.workbookSourceQuestion(question.id)
      .then((value) => { if (alive) { setDetail(value); setOriginal(value) } })
      .catch((cause) => { if (alive) setError(errorMessage(cause)) })
    return () => { alive = false }
  }, [question.id])
  const cancel = () => { if (!detail || JSON.stringify(detail) === JSON.stringify(original) || window.confirm('Bỏ các thay đổi chưa lưu?')) onCancel() }
  const changeRule = (change: (rule: WorkbookSourceRule) => WorkbookSourceRule) => setDetail((current) =>
    current?.rule ? { ...current, rule: change(current.rule) } : current)
  const changeOption = (id: string, value: string) => changeRule((rule) => ({ ...rule,
    options: rule.options.map((option) => option.id === id ? { ...option, text: value } : option) }))
  const changeAnswer = (answer: string[]) => changeRule((rule) => ({ ...rule, answer }))
  const changeFill = (id: string, value: string) => changeRule((rule) => {
    const accepted = { ...(rule.accepted as Record<string, string[]> | undefined) }
    delete accepted[id]
    return { ...rule, accepted, answer: [...rule.answer.filter((item) => !item.startsWith(`${id}:`)), `${id}:${value}`] }
  })

  // Tí Bot chép lời giải gốc (ảnh) thành chữ, hoặc tự giải nếu câu chưa có lời giải. Admin đọc lại rồi mới lưu.
  async function draftSolution() {
    if (!detail || drafting) return
    const current = detail.solution_text?.trim() ?? ''
    if (current && current !== 'Lời giải tham khảo từ tài liệu gốc.' && !window.confirm('Thay lời giải đang có bằng bản nháp của Tí Bot?')) return
    setDrafting(true)
    setError('')
    setDraftNote('')
    try {
      const { solution_text } = await api.admin.draftWorkbookSolution(question.id)
      setDetail((value) => (value ? { ...value, solution_text } : value))
      setDraftNote('Đây là bản nháp do Tí Bot (AI) soạn. Thầy cô đọc lại, sửa nếu cần rồi bấm "Lưu thay đổi".')
    } catch (cause) { setError(errorMessage(cause)) }
    finally { setDrafting(false) }
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!detail?.prompt_text.trim()) return setError('Hãy nhập nội dung câu hỏi.')
    setBusy(true)
    setError('')
    try {
      await api.admin.updateWorkbookSourceQuestion(question.id, {
        prompt_text: detail.prompt_text.trim(), rule: detail.rule, solution_text: detail.solution_text,
      })
      await onSaved()
    } catch (cause) { setError(errorMessage(cause)) }
    finally { setBusy(false) }
  }

  const rule = detail?.rule
  const groups = [...new Set(rule?.options.flatMap((option) => option.group ? [option.group] : []) ?? [])]
  const fillValue = (id: string) => rule?.answer.find((value) => value.startsWith(`${id}:`))?.slice(id.length + 1) ?? ''

  return <Modal eyebrow="Câu Vở bài tập từ dữ liệu nguồn" title="Sửa câu hỏi" onClose={cancel} size="max-w-5xl">
    <form onSubmit={submit} className="grid gap-4">
      <p className="rounded-xl bg-[#F7FAFF] p-4 text-sm font-semibold text-[#526987]">Hình ảnh và nguồn tài liệu hiện có được giữ lại. Bài làm cũ của học sinh vẫn được lưu khi câu hỏi thay đổi.</p>
      {!detail && !error && <div className="h-24 animate-pulse rounded-2xl bg-[#F7F9FE]" />}
      {detail && <>
        <label className="text-sm font-bold text-[#526987]">Nội dung câu hỏi</label>
        <LessonContentEditor compact visualImagePreview value={detail.prompt_text} onChange={(value) => { setDetail({ ...detail, prompt_text: value }); setError('') }} onUploadImage={async (file) => (await uploadLessonImage(file)).url} placeholder="Nội dung câu hỏi..." />
        {rule && <Section title="Lựa chọn và đáp án">
          {rule.mode === 'ordering' ? <>
            <p className="text-sm text-[#5A7192]">Sửa nội dung từng bước, rồi dùng mũi tên để đặt thứ tự đúng.</p>
            {rule.options.map((option) => <input key={option.id} value={option.text} onChange={(event) => changeOption(option.id, event.target.value)} aria-label={`Nội dung ${option.id}`} className={input} />)}
            <ol className="grid gap-2">{rule.answer.map((id, index) => <li key={id} className="flex items-center gap-2"><span className="min-w-0 flex-1 rounded-xl bg-[#F7F9FE] p-3 font-semibold">{index + 1}. {rule.options.find((option) => option.id === id)?.text}</span>
              <button type="button" disabled={index === 0} onClick={() => { const answer = [...rule.answer]; [answer[index - 1], answer[index]] = [answer[index], answer[index - 1]]; changeAnswer(answer) }} className={iconBtn}>↑</button>
              <button type="button" disabled={index === rule.answer.length - 1} onClick={() => { const answer = [...rule.answer]; [answer[index + 1], answer[index]] = [answer[index], answer[index + 1]]; changeAnswer(answer) }} className={iconBtn}>↓</button>
            </li>)}</ol>
          </> : rule.mode === 'fill' ? rule.options.map((option) => <div key={option.id} className="grid gap-2 sm:grid-cols-2">
            <input value={option.text} onChange={(event) => changeOption(option.id, event.target.value)} aria-label={`Tên ô ${option.id}`} className={input} />
            <input value={fillValue(option.id)} onChange={(event) => changeFill(option.id, event.target.value)} aria-label={`Đáp án ${option.id}`} className={input} />
          </div>) : <>
            {rule.mode === 'matching' && <p className="text-sm text-[#5A7192]">Chọn một đáp án đúng cho từng nhóm. Nội dung bên phải có thể sửa trong từng dòng.</p>}
            {rule.mode === 'matching' && groups.map((group, index) => <input key={index} value={group} onChange={(event) => changeRule((current) => ({ ...current,
              options: current.options.map((option) => option.group === group ? { ...option, group: event.target.value } : option),
            }))} aria-label={`Tên nhóm ${group}`} className={input} />)}
            {rule.options.map((option) => <div key={option.id} className="flex items-center gap-2">
              <input type={rule.mode === 'single_choice' || !!option.group ? 'radio' : 'checkbox'} name={option.group ? `answer-${option.group}` : `answer-${question.id}`} checked={rule.answer.includes(option.id)}
                onChange={(event) => {
                  const remaining = rule.answer.filter((id) => id !== option.id && (rule.mode !== 'single_choice') && (!option.group || !rule.options.some((item) => item.id === id && item.group === option.group)))
                  changeAnswer(event.target.checked ? [...remaining, option.id] : remaining)
                }} aria-label={`Đáp án đúng ${option.id}`} />
              {option.group && <span className="w-32 shrink-0 truncate text-sm font-bold text-[#526987]">{option.group}</span>}
              <input value={option.text} onChange={(event) => changeOption(option.id, event.target.value)} aria-label={`Lựa chọn ${option.id}`} className={smallInput} />
            </div>)}
            {groups.length > 0 && <p className="text-xs text-[#5A7192]">Các nhóm: {groups.join(', ')}</p>}
          </>}
        </Section>}
        {!rule && <p className="rounded-xl bg-amber-50 p-4 text-sm font-semibold text-amber-900">Câu tự luận: sau khi học sinh nộp bài, Tí Bot (AI) chấm điểm bằng cách so bài làm với lời giải bên dưới (cả chữ và ảnh lời giải gốc). Câu chưa có lời giải thì Tí Bot tự giải để chấm, nên thầy cô nên bổ sung lời giải.</p>}
        {!!detail.solution_images?.length && <div className="grid gap-2">
          <p className="text-sm font-bold text-[#526987]">Lời giải gốc trong tài liệu (chỉ xem, học sinh thấy sau khi nộp bài)</p>
          <div className="flex flex-wrap gap-3">{detail.solution_images.map((src, index) => <img key={index} src={src} alt={`Lời giải gốc ${index + 1}`} className="max-h-72 max-w-full rounded-xl border border-[#E0EAF8] object-contain" />)}</div>
        </div>}
        {!detail.solution_images?.length && !detail.solution_text?.trim() && <p role="note" className="rounded-xl bg-red-50 p-4 text-sm font-semibold text-red-700">Câu này chưa có lời giải trong dữ liệu nguồn. Hãy nhập lời giải, hoặc bấm "Nhờ Tí Bot soạn lời giải" rồi đọc lại trước khi lưu.</p>}
        <div className="grid gap-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label htmlFor={`solution-${question.id}`} className="text-sm font-bold text-[#526987]">Lời giải sau khi trả lời</label>
            {detail.ai_available !== false && <button type="button" onClick={() => void draftSolution()} disabled={drafting} className="rounded-xl border border-[#C9D9F1] px-3 py-2 text-sm font-extrabold text-[#2465DE] transition hover:bg-[#F4F8FF] disabled:opacity-50">
              {drafting ? '🤖 Tí Bot đang soạn…' : detail.solution_images?.length ? '🤖 Nhờ Tí Bot chép lời giải gốc thành chữ' : '🤖 Nhờ Tí Bot soạn lời giải'}
            </button>}
          </div>
          <textarea id={`solution-${question.id}`} rows={5} maxLength={100000} value={detail.solution_text ?? ''} onChange={(event) => { setDetail({ ...detail, solution_text: event.target.value }); setDraftNote('') }} className={`${input} resize-y`} />
          {draftNote && <p role="status" className="rounded-xl bg-[#EAF2FF] p-3 text-sm font-semibold text-[#2465DE]">{draftNote}</p>}
        </div>
      </>}
      {question.images.length > 0 && <div className="flex flex-wrap gap-3">{question.images.map((path) => <img key={path} src={api.workbookImage(path)} alt="Hình của câu hỏi nguồn" className="max-h-36 rounded-xl border border-[#E0EAF8] object-contain" />)}</div>}
      {error && <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm font-bold text-red-600">{error}</p>}
      <div className="flex justify-end gap-3"><button type="button" onClick={cancel} className={backBtn}>Hủy</button><button type="submit" disabled={busy || !detail} className={primaryBtn}>{busy ? 'Đang lưu…' : 'Lưu thay đổi'}</button></div>
    </form>
  </Modal>
}

function WorkbookQuestions({ lesson, subtitle, onBack }: { lesson: LessonCatalogItem; subtitle: string; onBack: () => void }) {
  const [questions, setQuestions] = useState<AdminWorkbookQuestion[] | null>(null)
  const [manualRows, setManualRows] = useState<AdminExercise[]>([])
  const [units, setUnits] = useState<AdminKnowledgeUnit[]>([])
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [dialog, setDialog] = useState<{ kind: 'form' | 'view' | 'source_edit'; row: AdminExercise | null; question?: AdminWorkbookQuestion } | null>(null)
  const [knowledgeVersion, setKnowledgeVersion] = useState(0)

  const reload = useCallback(async () => {
    const [all, exercises] = await Promise.all([api.admin.workbookQuestions(), api.admin.exercises(lesson.id)])
    setQuestions(all.filter((q) => q.grade_level === lesson.grade_level && q.series_code === lesson.series_code && q.lesson_code === lesson.code))
    setManualRows(exercises.filter((row) => isWorkbookRow(row) && row.source_locator === 'admin_workbook' && row.is_active))
    setKnowledgeVersion((version) => version + 1)
  }, [lesson.id, lesson.grade_level, lesson.series_code, lesson.code])

  useEffect(() => {
    let alive = true
    Promise.all([api.admin.workbookQuestions(), api.admin.exercises(lesson.id)])
      .then(([all, exercises]) => {
        if (!alive) return
        setQuestions(all.filter((q) => q.grade_level === lesson.grade_level && q.series_code === lesson.series_code && q.lesson_code === lesson.code))
        setManualRows(exercises.filter((row) => isWorkbookRow(row) && row.source_locator === 'admin_workbook' && row.is_active))
      })
      .catch((cause) => { if (alive) setError(errorMessage(cause)) })
    api.admin.knowledgeUnits(lesson.grade_level)
      .then((result) => { if (alive) setUnits(result) })
      .catch(() => { /* Vẫn cho quản lý câu hỏi nếu chưa tải được danh sách kiến thức. */ })
    return () => { alive = false }
  }, [lesson.id, lesson.grade_level, lesson.series_code, lesson.code])

  async function remove(question: AdminWorkbookQuestion, row?: AdminExercise) {
    if (!window.confirm('Xóa câu Vở bài tập này? Học sinh sẽ không còn thấy câu hỏi.')) return
    setError('')
    try {
      if (row) await api.admin.deleteWorkbookQuestion(row.id)
      else await api.admin.deleteWorkbookSourceQuestion(question.id)
      await reload()
    } catch (cause) { setError(errorMessage(cause)) }
  }

  const keyword = search.trim().toLocaleLowerCase('vi')
  const visible = questions?.filter((q) => !keyword || plainText(q.prompt).toLocaleLowerCase('vi').includes(keyword)) ?? []

  return <>
    <PageHeader icon="📒" iconBg="bg-[#E7F5ED]" title={`${lesson.title} · Vở bài tập`} subtitle={subtitle} back="← Chọn loại câu hỏi" onBack={onBack} />
    {error && <p role="alert" className="mb-4 rounded-2xl bg-red-50 px-4 py-3 font-semibold text-red-600">{error}</p>}
    <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
      <div className="mb-5 flex min-w-0 flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
        <div className="min-w-0"><h2 className="text-xl font-black text-[#193456]">Câu hỏi Vở bài tập</h2><p className="mt-1 text-sm font-semibold text-[#5A7192]">{questions ? `${questions.length} câu trong bài học · ` : 'Đang tải câu hỏi…'}</p></div>
        <div className="flex min-w-0 flex-col gap-3 sm:flex-row sm:items-center">
          <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Tìm câu hỏi..." aria-label="Tìm câu hỏi Vở bài tập" className={`${searchBox} min-w-0 sm:flex-1 xl:w-64 xl:flex-none`} />
          <button type="button" onClick={() => setDialog({ kind: 'form', row: null })} className={`${primaryBtn} max-w-full whitespace-normal text-center`}>+ Thêm câu hỏi Vở bài tập</button>
        </div>
      </div>
      {!questions ? (error ? <p className="rounded-2xl bg-[#F7F9FE] p-8 text-center font-semibold text-[#5A7192]">Chưa tải được danh sách câu hỏi. Hãy thử lại sau.</p> : <div className="h-24 animate-pulse rounded-2xl bg-[#F7F9FE]" />) : visible.length === 0 ? (
        <p className="rounded-2xl bg-[#F7F9FE] p-8 text-center font-semibold text-[#5A7192]">{keyword ? 'Không tìm thấy câu hỏi.' : 'Bài này chưa có câu Vở bài tập. Bấm "+ Thêm câu hỏi Vở bài tập" để bắt đầu.'}</p>
      ) : <ul className="grid gap-3">
        {visible.map((question) => {
          const row = manualRows.find((item) => item.id === question.id)
          return <li key={question.id} className="flex flex-wrap items-center gap-4 rounded-2xl border border-[#E0EAF8] p-4 sm:p-5">
            <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#E7F5ED] text-lg font-black text-emerald-700">{(questions?.indexOf(question) ?? 0) + 1}</span>
            <div className="min-w-0 flex-1">
              <p className="line-clamp-2 font-bold text-[#193456]">{plainText(question.prompt)}</p>
              <div className="mt-2 flex flex-wrap gap-2 text-xs font-extrabold">
                <span className="rounded-full bg-[#E7F5ED] px-2.5 py-1 text-emerald-700">{question.manual ? 'Admin biên soạn' : 'Dữ liệu nguồn'}</span>
                <span className="rounded-full bg-[#F1F5FC] px-2.5 py-1 text-[#526987]">{question.graded ? 'Chấm tự động' : 'Tí Bot (AI) chấm'}</span>
                {!question.has_solution && <span className="rounded-full bg-amber-50 px-2.5 py-1 text-amber-800">Chưa có lời giải</span>}
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              <button type="button" onClick={() => setDialog({ kind: 'view', row: row ?? null, question })} className="rounded-xl bg-[#2465DE] px-4 py-2 text-sm font-bold text-white hover:bg-blue-700">Xem</button>
              <button type="button" onClick={() => setDialog(row ? { kind: 'form', row } : { kind: 'source_edit', row: null, question })} className="rounded-xl border border-[#D8E5F7] px-4 py-2 text-sm font-bold text-[#2465DE] hover:bg-[#F4F8FF]">Sửa</button>
              <button type="button" onClick={() => void remove(question, row)} className="rounded-xl border border-red-200 px-4 py-2 text-sm font-bold text-red-600 hover:bg-red-50">Xóa</button>
            </div>
          </li>
        })}
      </ul>}
    </section>
    <WorkbookKnowledge key={knowledgeVersion} lesson={lesson} units={units} />
    {dialog?.kind === 'form' && <QuestionFormModal kind="workbook" lesson={lesson} initial={dialog.row} units={units} onCancel={() => setDialog(null)} onSaved={async () => { await reload(); setDialog(null) }} />}
    {dialog?.kind === 'source_edit' && dialog.question && <SourceQuestionEditModal question={dialog.question} onCancel={() => setDialog(null)} onSaved={async () => { await reload(); setDialog(null) }} />}
    {dialog?.kind === 'view' && dialog.row && <QuestionView row={dialog.row} index={questions?.findIndex((q) => q.id === dialog.row?.id) ?? 0} onClose={() => setDialog(null)} onEdit={() => setDialog({ kind: 'form', row: dialog.row })} />}
    {dialog?.kind === 'view' && !dialog.row && dialog.question && <Modal eyebrow="Câu Vở bài tập từ dữ liệu nguồn" title={dialog.question.title} onClose={() => setDialog(null)} size="max-w-3xl">
      <div className="grid max-h-[65vh] gap-4 overflow-y-auto"><LessonContent content={dialog.question.prompt} />
        {dialog.question.images.map((path) => <img key={path} src={api.workbookImage(path)} alt="Hình minh họa câu hỏi" className="max-h-80 max-w-full object-contain" />)}
        <p className="text-sm font-semibold text-[#5A7192]">Nguồn: {dialog.question.source_title}. Câu nguồn được quản lý trong bộ dữ liệu Vở bài tập.</p>
      </div>
      <div className="mt-5 flex justify-end"><button type="button" onClick={() => setDialog({ kind: 'source_edit', row: null, question: dialog.question })} className={backBtn}>Sửa nội dung</button></div>
    </Modal>}
  </>
}

function LessonQuestions({ lesson, subtitle, onBack }: { lesson: LessonCatalogItem; subtitle: string; onBack: () => void }) {
  const [kind, setKind] = useState<'practice' | 'workbook' | null>(null)
  if (kind === 'practice') return <PracticeQuestions lesson={lesson} subtitle={subtitle} onBack={() => setKind(null)} />
  if (kind === 'workbook') return <WorkbookQuestions lesson={lesson} subtitle={subtitle} onBack={() => setKind(null)} />
  return <>
    <PageHeader icon="❓" iconBg="bg-[#EAF2FF]" title={lesson.title} subtitle={`${subtitle} · Chọn loại câu hỏi`} back="← Danh sách bài học" onBack={onBack} />
    <div className="grid gap-5 md:grid-cols-2">
      <button type="button" onClick={() => setKind('practice')} className="rounded-3xl border border-[#D8E5F7] bg-white p-7 text-left shadow-sm transition hover:-translate-y-0.5 hover:border-[#2465DE] hover:shadow-md">
        <span className="text-4xl">🤖</span><h2 className="mt-4 text-2xl font-black text-[#193456]">Câu hỏi luyện tập</h2>
        <p className="mt-2 text-base text-[#5A7192]">Thêm và duyệt câu hỏi cho Tí Bot. Câu cần kiến thức chính và 3 gợi ý để học sinh luyện tập.</p>
        <span className="mt-5 inline-block font-extrabold text-[#2465DE]">Quản lý câu luyện tập →</span>
      </button>
      <button type="button" onClick={() => setKind('workbook')} className="rounded-3xl border border-emerald-200 bg-white p-7 text-left shadow-sm transition hover:-translate-y-0.5 hover:border-emerald-500 hover:shadow-md">
        <span className="text-4xl">📒</span><h2 className="mt-4 text-2xl font-black text-[#193456]">Câu hỏi Vở bài tập</h2>
        <p className="mt-2 text-base text-[#5A7192]">Xem câu hỏi từ dữ liệu Vở bài tập hoặc thêm câu mới cho học sinh làm và được lưu kết quả.</p>
        <span className="mt-5 inline-block font-extrabold text-emerald-700">Quản lý câu Vở bài tập →</span>
      </button>
    </div>
  </>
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
            <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-lg">Chọn lớp → chủ đề → bài học, rồi chọn câu hỏi luyện tập hoặc Vở bài tập.</p>
          </header>
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-3">
            {GRADE_OPTIONS.map((option) => <AdminGradeCard key={option.id} option={option} action="Xem chủ đề →" onOpen={() => setParams({ grade: String(option.id) })} />)}
          </div>
        </>
      )}
    </div>
  )
}
