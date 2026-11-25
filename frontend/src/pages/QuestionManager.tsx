import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { useSearchParams } from 'react-router-dom'
import type { LessonCatalogItem } from '../lib/api'
import { GRADE_OPTIONS, isSupportedGrade } from '../lib/grades'
import { TOPIC_THEMES, groupTopics, useGradeLessons } from '../lib/useGradeLessons'
import LessonContent from '../components/LessonContent'
import LessonContentEditor from '../components/admin/LessonContentEditor'
import AdminGradeCard from '../components/admin/AdminGradeCard'

/*
 * Quản lý câu hỏi: Lớp → Chủ đề → Bài học → Câu hỏi của bài.
 * Lớp/chủ đề/bài học lấy thật từ Backend. Backend chưa có API đọc/ghi câu hỏi
 * nên câu hỏi chỉ soạn trên trang; các trường bám theo bảng `exercises`
 * (question_type, cognitive_level, prompt_text, answer, explanation, review_status)
 * và `exercise_hints` (3 cấp gợi ý) để sau này nối API.
 * Vị trí đang xem nằm trên URL (?grade=3&topic=…&lesson=…).
 */

type QuestionType = 'multiple_choice' | 'true_false' | 'image' | 'matching' | 'drag_drop' | 'fill_answer' | 'ordering' | 'scenario'
type Level = 'recognition' | 'understanding' | 'application'
type Review = 'draft' | 'pending_review' | 'approved'
type Pair = { left: string; right: string }

type Question = {
  key: string
  type: QuestionType
  level: Level
  review: Review
  /** Đề bài, viết bằng Markdown (có thể chèn ảnh). */
  prompt: string
  /** Lựa chọn: trắc nghiệm, chọn hình, tình huống. */
  options: string[]
  correct: number
  /** Đúng/Sai. */
  truth: boolean
  /** Điền đáp án: các đáp án được chấp nhận. */
  accepted: string[]
  /** Sắp xếp: các bước theo thứ tự đúng. */
  items: string[]
  /** Nối cặp / kéo thả vào nhóm. */
  pairs: Pair[]
  explanation: string
  hints: [string, string, string]
}

const TYPES: Record<QuestionType, { label: string; icon: string; color: string }> = {
  multiple_choice: { label: 'Trắc nghiệm', icon: '🔘', color: 'bg-[#EAF2FF] text-[#2465DE]' },
  true_false: { label: 'Đúng / Sai', icon: '✅', color: 'bg-emerald-50 text-emerald-700' },
  image: { label: 'Chọn hình', icon: '🖼️', color: 'bg-pink-50 text-pink-700' },
  matching: { label: 'Nối cặp', icon: '🔗', color: 'bg-violet-50 text-violet-700' },
  drag_drop: { label: 'Kéo thả vào nhóm', icon: '🧲', color: 'bg-orange-50 text-orange-700' },
  fill_answer: { label: 'Điền đáp án', icon: '✏️', color: 'bg-amber-50 text-amber-700' },
  ordering: { label: 'Sắp xếp thứ tự', icon: '🔢', color: 'bg-sky-50 text-sky-700' },
  scenario: { label: 'Tình huống', icon: '🎭', color: 'bg-teal-50 text-teal-700' },
}
const LEVELS: Record<Level, string> = { recognition: 'Nhận biết', understanding: 'Thông hiểu', application: 'Vận dụng' }
const REVIEWS: Record<Review, { label: string; color: string }> = {
  draft: { label: 'Bản nháp', color: 'bg-slate-100 text-slate-600' },
  pending_review: { label: 'Chờ duyệt', color: 'bg-amber-50 text-amber-700' },
  approved: { label: 'Đã duyệt', color: 'bg-emerald-50 text-emerald-700' },
}
const usesOptions = (type: QuestionType) => type === 'multiple_choice' || type === 'image' || type === 'scenario'
const usesPairs = (type: QuestionType) => type === 'matching' || type === 'drag_drop'

let localId = 0
const newKey = () => `q-${++localId}`
const blank = (): Question => ({
  key: '', type: 'multiple_choice', level: 'recognition', review: 'draft', prompt: '',
  options: ['', '', '', ''], correct: 0, truth: true, accepted: [''], items: ['', '', ''],
  pairs: [{ left: '', right: '' }, { left: '', right: '' }], explanation: '', hints: ['', '', ''],
})

const input = 'w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 text-base font-medium text-[#193456] outline-none transition focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100'
const smallInput = 'min-w-0 flex-1 rounded-xl border border-[#D8E5F7] bg-white px-3 py-2.5 text-base text-[#193456] outline-none transition focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100'
const primaryBtn = 'shrink-0 rounded-2xl bg-[#2465DE] px-5 py-3 font-extrabold text-white shadow-sm transition hover:bg-blue-700'
const backBtn = 'shrink-0 rounded-2xl border border-[#D8E5F7] bg-white px-5 py-3 font-extrabold text-[#2465DE] transition hover:bg-[#F4F8FF]'
const searchBox = 'w-full rounded-2xl border border-[#D8E5F7] bg-[#F9FBFF] px-4 py-3 text-[#193456] outline-none transition placeholder:text-[#91A2BA] focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100 sm:w-72'
const iconBtn = 'flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[#D8E5F7] text-[#526987] transition hover:bg-[#F4F8FF] disabled:opacity-30'
const note = '💡 Lớp, chủ đề, bài học lấy từ hệ thống. Câu hỏi hiện chỉ soạn trên trang này (Backend chưa có API lưu câu hỏi).'

/** Một dòng tóm tắt đề bài (bỏ ký hiệu Markdown, ảnh). */
const plainText = (markdown: string) => markdown
  .replace(/!\[[^\]]*\]\([^)]*\)/g, '🖼️')
  .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
  .replace(/[#>*_`|-]+/g, ' ')
  .replace(/\s+/g, ' ')
  .trim()

const isImage = (text: string) => /^https?:\/\/\S+$/i.test(text.trim())

/* ---------- Khung dùng chung ---------- */

function Modal({ eyebrow, title, onClose, children, size = 'max-w-xl' }: {
  eyebrow: string; title: string; onClose: () => void; children: ReactNode; size?: string
}) {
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

function PageHeader({ icon, iconBg, title, subtitle, back, onBack }: {
  icon: string; iconBg: string; title: string; subtitle: string; back?: string; onBack?: () => void
}) {
  return (
    <header className="mb-7 flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex items-center gap-4">
        <div className={`flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl text-3xl ${iconBg}`}>{icon}</div>
        <div>
          <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">{title}</h1>
          <p className="mt-1 text-base font-semibold text-[#5A7192] sm:text-lg">{subtitle}</p>
        </div>
      </div>
      {back && <button type="button" onClick={onBack} className={backBtn}>{back}</button>}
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

/** Danh sách dòng nhập có thêm / xóa / đổi chỗ. */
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
      <button type="button" onClick={() => onChange([...values, ''])} className="justify-self-start rounded-xl border-2 border-dashed border-[#D8E5F7] px-4 py-2 text-sm font-extrabold text-[#2465DE] transition hover:border-[#2465DE] hover:bg-[#F4F8FF]">
        + Thêm dòng
      </button>
    </div>
  )
}

/* ---------- Form câu hỏi ---------- */

function QuestionForm({ lessonTitle, initial, onSave, onCancel }: {
  lessonTitle: string; initial: Question | null; onSave: (question: Question) => void; onCancel: () => void
}) {
  const [q, setQ] = useState<Question>(() => initial ? structuredClone(initial) : blank())
  const [error, setError] = useState('')
  const set = <K extends keyof Question>(key: K, value: Question[K]) => { setQ((current) => ({ ...current, [key]: value })); setError('') }

  const dirty = JSON.stringify(q) !== JSON.stringify(initial ?? blank())
  const cancel = () => { if (!dirty || window.confirm('Bỏ các thay đổi chưa lưu?')) onCancel() }

  function validate(): string {
    if (!q.prompt.trim()) return 'Hãy nhập đề bài.'
    if (usesOptions(q.type)) {
      const filled = q.options.filter((option) => option.trim())
      if (filled.length < 2) return 'Cần ít nhất 2 lựa chọn.'
      if (!q.options[q.correct]?.trim()) return 'Hãy chọn đáp án đúng (lựa chọn đó không được để trống).'
    }
    if (q.type === 'fill_answer' && !q.accepted.some((answer) => answer.trim())) return 'Hãy nhập ít nhất 1 đáp án được chấp nhận.'
    if (q.type === 'ordering' && q.items.filter((item) => item.trim()).length < 2) return 'Cần ít nhất 2 bước để sắp xếp.'
    if (usesPairs(q.type) && q.pairs.filter((pair) => pair.left.trim() && pair.right.trim()).length < 2) return 'Cần ít nhất 2 cặp đầy đủ hai bên.'
    return ''
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    const message = validate()
    if (message) return setError(message)
    // Bỏ các dòng trống; giữ đúng vị trí đáp án đúng sau khi lọc.
    const correctText = q.options[q.correct]
    const options = usesOptions(q.type) ? q.options.filter((option) => option.trim()) : q.options
    onSave({
      ...q,
      key: q.key || newKey(),
      options,
      correct: usesOptions(q.type) ? Math.max(0, options.indexOf(correctText)) : q.correct,
      accepted: q.accepted.map((answer) => answer.trim()).filter(Boolean),
      items: q.items.map((item) => item.trim()).filter(Boolean),
      pairs: q.pairs.filter((pair) => pair.left.trim() && pair.right.trim()),
      explanation: q.explanation.trim(),
      hints: q.hints.map((hint) => hint.trim()) as Question['hints'],
    })
  }

  return (
    <Modal eyebrow={lessonTitle} title={initial ? 'Sửa câu hỏi' : 'Thêm câu hỏi'} onClose={cancel} size="max-w-6xl">
      <form onSubmit={submit} className="grid gap-5">
        {/* Dạng câu hỏi */}
        <div>
          <p className="mb-2 text-sm font-bold text-[#526987]">Dạng câu hỏi</p>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {(Object.keys(TYPES) as QuestionType[]).map((type) => (
              <button
                key={type} type="button" onClick={() => set('type', type)} aria-pressed={q.type === type}
                className={`flex items-center gap-2 rounded-xl border-2 px-3 py-2.5 text-left text-sm font-bold transition ${q.type === type ? 'border-[#2465DE] bg-[#EAF2FF] text-[#193456]' : 'border-[#E0EAF8] text-[#526987] hover:border-[#B9CEF0]'}`}
              >
                <span className="text-lg">{TYPES[type].icon}</span>{TYPES[type].label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <label className="grid gap-2 text-sm font-bold text-[#526987]">
            Mức độ
            <select value={q.level} onChange={(event) => set('level', event.target.value as Level)} className={input}>
              {(Object.keys(LEVELS) as Level[]).map((level) => <option key={level} value={level}>{LEVELS[level]}</option>)}
            </select>
          </label>
          <label className="grid gap-2 text-sm font-bold text-[#526987]">
            Trạng thái duyệt
            <select value={q.review} onChange={(event) => set('review', event.target.value as Review)} className={input}>
              {(Object.keys(REVIEWS) as Review[]).map((review) => <option key={review} value={review}>{REVIEWS[review].label}</option>)}
            </select>
          </label>
        </div>

        <div className="grid gap-2">
          <p className="text-sm font-bold text-[#526987]">
            {q.type === 'scenario' ? 'Tình huống và câu hỏi' : 'Đề bài'}
            <span className="font-semibold text-[#91A2BA]"> · có thể chèn ảnh, chữ đậm, khung mẹo…</span>
          </p>
          <LessonContentEditor
            compact value={q.prompt} onChange={(value) => set('prompt', value)}
            placeholder={q.type === 'scenario' ? 'Mô tả tình huống, rồi đặt câu hỏi cho học sinh...' : 'Ví dụ: Bộ phận nào dùng để gõ chữ vào máy tính?'}
          />
        </div>

        {/* Đáp án theo từng dạng */}
        <Section title="Đáp án">
          {usesOptions(q.type) && <>
            <p className="text-sm text-[#5A7192]">
              Bấm vòng tròn để đánh dấu <b>đáp án đúng</b>.{q.type === 'image' && ' Mỗi lựa chọn có thể là emoji, chữ hoặc link ảnh (https://...).'}
            </p>
            <ListEditor
              values={q.options} min={2}
              onChange={(options) => setQ((current) => ({ ...current, options, correct: Math.min(current.correct, options.length - 1) }))}
              placeholder={(i) => `Lựa chọn ${String.fromCharCode(65 + i)}`}
              renderLead={(i) => (
                <button
                  type="button" onClick={() => set('correct', i)} aria-pressed={q.correct === i} aria-label={`Chọn ${String.fromCharCode(65 + i)} là đáp án đúng`}
                  className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full border-2 text-sm font-black transition ${q.correct === i ? 'border-emerald-500 bg-emerald-500 text-white' : 'border-[#D8E5F7] text-[#526987] hover:border-emerald-400'}`}
                >
                  {q.correct === i ? '✓' : String.fromCharCode(65 + i)}
                </button>
              )}
            />
          </>}

          {q.type === 'true_false' && (
            <div className="flex gap-3">
              {[true, false].map((value) => (
                <button
                  key={String(value)} type="button" onClick={() => set('truth', value)} aria-pressed={q.truth === value}
                  className={`flex-1 rounded-2xl border-2 px-4 py-4 text-lg font-black transition ${q.truth === value ? (value ? 'border-emerald-500 bg-emerald-50 text-emerald-700' : 'border-red-400 bg-red-50 text-red-600') : 'border-[#E0EAF8] text-[#526987]'}`}
                >
                  {value ? '✅ Đúng' : '❌ Sai'}
                </button>
              ))}
            </div>
          )}

          {q.type === 'fill_answer' && <>
            <p className="text-sm text-[#5A7192]">Học sinh gõ một trong các đáp án dưới đây là được tính đúng (không phân biệt hoa/thường).</p>
            <ListEditor values={q.accepted} onChange={(accepted) => set('accepted', accepted)} placeholder={(i) => (i === 0 ? 'Đáp án chính' : `Cách viết khác ${i}`)} />
          </>}

          {q.type === 'ordering' && <>
            <p className="text-sm text-[#5A7192]">Nhập các bước <b>theo đúng thứ tự</b>. Khi học sinh làm bài, các bước sẽ bị xáo trộn.</p>
            <ListEditor values={q.items} min={2} ordered onChange={(items) => set('items', items)} placeholder={(i) => `Bước ${i + 1}`}
              renderLead={(i) => <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-sky-50 font-black text-sky-700">{i + 1}</span>} />
          </>}

          {usesPairs(q.type) && <>
            <p className="text-sm text-[#5A7192]">
              {q.type === 'matching' ? 'Mỗi dòng là một cặp nối đúng: bên trái ↔ bên phải.' : 'Mỗi dòng: thẻ học sinh kéo → nhóm đúng của thẻ đó. Nhiều thẻ có thể chung một nhóm.'}
            </p>
            {q.pairs.map((pair, index) => (
              <div key={index} className="flex items-center gap-2">
                <input value={pair.left} onChange={(event) => set('pairs', q.pairs.map((p, i) => (i === index ? { ...p, left: event.target.value } : p)))} placeholder={q.type === 'matching' ? 'Bên trái' : 'Thẻ'} aria-label={`Cặp ${index + 1} bên trái`} className={smallInput} />
                <span className="font-black text-[#91A2BA]">{q.type === 'matching' ? '↔' : '→'}</span>
                <input value={pair.right} onChange={(event) => set('pairs', q.pairs.map((p, i) => (i === index ? { ...p, right: event.target.value } : p)))} placeholder={q.type === 'matching' ? 'Bên phải' : 'Nhóm'} aria-label={`Cặp ${index + 1} bên phải`} className={smallInput} />
                <button type="button" onClick={() => set('pairs', q.pairs.filter((_, i) => i !== index))} disabled={q.pairs.length <= 2} aria-label="Xóa cặp" className={`${iconBtn} hover:text-red-600`}>✕</button>
              </div>
            ))}
            <button type="button" onClick={() => set('pairs', [...q.pairs, { left: '', right: '' }])} className="justify-self-start rounded-xl border-2 border-dashed border-[#D8E5F7] px-4 py-2 text-sm font-extrabold text-[#2465DE] transition hover:border-[#2465DE] hover:bg-[#F4F8FF]">
              + Thêm cặp
            </button>
          </>}
        </Section>

        <div className="grid gap-5 lg:grid-cols-2">
          <Section title="💬 Giải thích (hiện sau khi trả lời)">
            <textarea rows={4} value={q.explanation} onChange={(event) => set('explanation', event.target.value)} placeholder="Vì sao đáp án này đúng?" className={`${input} resize-y`} />
          </Section>
          <Section title="🪜 Gợi ý 3 cấp (từ nhẹ đến rõ)">
            {q.hints.map((hint, index) => (
              <div key={index} className="flex items-center gap-2">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-amber-50 font-black text-amber-700">{index + 1}</span>
                <input value={hint} onChange={(event) => set('hints', q.hints.map((h, i) => (i === index ? event.target.value : h)) as Question['hints'])} placeholder={['Gợi ý nhẹ', 'Gợi ý rõ hơn', 'Gần như chỉ ra đáp án'][index]} aria-label={`Gợi ý cấp ${index + 1}`} className={smallInput} />
              </div>
            ))}
          </Section>
        </div>

        {error && <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm font-bold text-red-600">{error}</p>}

        <div className="flex flex-col-reverse justify-end gap-3 sm:flex-row">
          <button type="button" onClick={cancel} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#526987] transition hover:bg-[#F7F9FE]">Hủy</button>
          <button type="submit" className="rounded-xl bg-[#2465DE] px-6 py-3 font-extrabold text-white transition hover:bg-blue-700">Lưu câu hỏi</button>
        </div>
      </form>
    </Modal>
  )
}

/* ---------- Xem câu hỏi như học sinh + đáp án ---------- */

function Choice({ text, correct, label }: { text: string; correct: boolean; label: string }) {
  return (
    <li className={`flex items-center gap-3 rounded-2xl border-2 p-3 ${correct ? 'border-emerald-400 bg-emerald-50' : 'border-[#E0EAF8]'}`}>
      <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-black ${correct ? 'bg-emerald-500 text-white' : 'bg-[#F1F5FC] text-[#526987]'}`}>{correct ? '✓' : label}</span>
      {isImage(text) ? <img src={text} alt={`Lựa chọn ${label}`} className="max-h-28 rounded-xl" /> : <span className="text-base font-bold text-[#193456]">{text}</span>}
    </li>
  )
}

function QuestionView({ question, index, onEdit, onClose }: { question: Question; index: number; onEdit: () => void; onClose: () => void }) {
  const type = TYPES[question.type]
  const groups = [...new Set(question.pairs.map((pair) => pair.right))]

  return (
    <Modal eyebrow={`${type.icon} ${type.label} · ${LEVELS[question.level]}`} title={`Câu ${index + 1}`} onClose={onClose} size="max-w-3xl">
      <div className="grid max-h-[65vh] gap-5 overflow-y-auto pr-1">
        <section className="rounded-2xl border border-[#E0EAF8] p-5"><LessonContent content={question.prompt} /></section>

        <section>
          <h3 className="mb-2 text-base font-black text-[#193456]">Đáp án</h3>
          {usesOptions(question.type) && (
            <ul className={`grid gap-2 ${question.type === 'image' ? 'sm:grid-cols-2' : ''}`}>
              {question.options.map((option, i) => <Choice key={i} text={option} correct={i === question.correct} label={String.fromCharCode(65 + i)} />)}
            </ul>
          )}
          {question.type === 'true_false' && (
            <p className={`inline-block rounded-2xl px-5 py-3 text-lg font-black ${question.truth ? 'bg-emerald-50 text-emerald-700' : 'bg-red-50 text-red-600'}`}>{question.truth ? '✅ Đúng' : '❌ Sai'}</p>
          )}
          {question.type === 'fill_answer' && (
            <div className="flex flex-wrap gap-2">{question.accepted.map((answer) => <span key={answer} className="rounded-xl bg-emerald-50 px-4 py-2 font-bold text-emerald-700">{answer}</span>)}</div>
          )}
          {question.type === 'ordering' && (
            <ol className="grid gap-2">
              {question.items.map((item, i) => (
                <li key={i} className="flex items-center gap-3 rounded-2xl bg-[#F9FBFF] p-3">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-sky-100 font-black text-sky-700">{i + 1}</span>
                  <span className="font-bold text-[#193456]">{item}</span>
                </li>
              ))}
            </ol>
          )}
          {question.type === 'matching' && (
            <ul className="grid gap-2">
              {question.pairs.map((pair, i) => (
                <li key={i} className="grid grid-cols-[1fr_auto_1fr] items-center gap-3 rounded-2xl bg-[#F9FBFF] p-3 font-bold text-[#193456]">
                  <span>{pair.left}</span><span className="text-violet-500">↔</span><span>{pair.right}</span>
                </li>
              ))}
            </ul>
          )}
          {question.type === 'drag_drop' && (
            <div className="grid gap-3 sm:grid-cols-2">
              {groups.map((group) => (
                <div key={group} className="rounded-2xl border-2 border-dashed border-orange-200 bg-orange-50/50 p-3">
                  <p className="mb-2 font-black text-orange-700">{group}</p>
                  <div className="flex flex-wrap gap-2">
                    {question.pairs.filter((pair) => pair.right === group).map((pair, i) => <span key={i} className="rounded-xl bg-white px-3 py-1.5 font-bold text-[#193456] shadow-sm">{pair.left}</span>)}
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        {question.explanation && (
          <section className="rounded-2xl bg-[#EAF2FF] p-4">
            <h3 className="font-black text-[#2465DE]">💬 Giải thích</h3>
            <p className="mt-1 whitespace-pre-line text-base text-[#193456]">{question.explanation}</p>
          </section>
        )}
        {question.hints.some(Boolean) && (
          <section className="rounded-2xl bg-[#FFF8E6] p-4">
            <h3 className="font-black text-amber-800">🪜 Gợi ý</h3>
            <ol className="mt-1 grid gap-1">
              {question.hints.map((hint, i) => hint && <li key={i} className="text-base text-[#7A5A00]"><b>Cấp {i + 1}:</b> {hint}</li>)}
            </ol>
          </section>
        )}
      </div>
      <div className="mt-6 flex justify-end">
        <button type="button" onClick={onEdit} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#2465DE] transition hover:bg-[#F4F8FF]">Sửa câu hỏi</button>
      </div>
    </Modal>
  )
}

/* ---------- Bước 4: câu hỏi của một bài ---------- */

type Dialog = { kind: 'form'; question: Question | null } | { kind: 'view'; question: Question } | null

function LessonQuestions({ lesson, questions, setQuestions, subtitle, onBack }: {
  lesson: LessonCatalogItem; questions: Question[]; setQuestions: (update: (list: Question[]) => Question[]) => void
  subtitle: string; onBack: () => void
}) {
  const [dialog, setDialog] = useState<Dialog>(null)
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState<QuestionType | 'all'>('all')
  const close = () => setDialog(null)

  const keyword = search.trim().toLocaleLowerCase('vi')
  const visible = questions.filter((question) =>
    (typeFilter === 'all' || question.type === typeFilter) && (!keyword || plainText(question.prompt).toLocaleLowerCase('vi').includes(keyword)))
  const usedTypes = [...new Set(questions.map((question) => question.type))]

  function save(question: Question) {
    setQuestions((list) => (list.some((item) => item.key === question.key)
      ? list.map((item) => (item.key === question.key ? question : item))
      : [...list, question]))
    close()
  }

  function remove(question: Question) {
    if (window.confirm(`Xóa câu hỏi "${plainText(question.prompt).slice(0, 60)}"?`)) setQuestions((list) => list.filter((item) => item.key !== question.key))
  }

  const stats = [
    { label: 'Câu hỏi', value: questions.length, icon: '❓' },
    { label: 'Đã duyệt', value: questions.filter((question) => question.review === 'approved').length, icon: '✅' },
    { label: 'Chờ duyệt', value: questions.filter((question) => question.review === 'pending_review').length, icon: '⏳' },
  ]

  return (
    <>
      <PageHeader icon="❓" iconBg="bg-[#EAF2FF]" title={lesson.title} subtitle={subtitle} back="← Danh sách bài học" onBack={onBack} />

      <div className="mb-6 grid grid-cols-3 gap-4">
        {stats.map((stat) => (
          <div key={stat.label} className="flex items-center gap-3 rounded-3xl border border-[#D8E5F7] bg-white p-4 shadow-sm">
            <div className="hidden h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#EAF2FF] text-2xl sm:flex">{stat.icon}</div>
            <div>
              <p className="text-sm font-bold text-[#5A7192]">{stat.label}</p>
              <p className="text-2xl font-black text-[#193456]">{stat.value}</p>
            </div>
          </div>
        ))}
      </div>

      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
        <div className="mb-6 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap gap-2" role="group" aria-label="Lọc theo dạng câu hỏi">
            {(['all', ...usedTypes] as const).map((type) => (
              <button
                key={type} type="button" onClick={() => setTypeFilter(type)} aria-pressed={typeFilter === type}
                className={`rounded-full px-4 py-2 text-sm font-bold transition ${typeFilter === type ? 'bg-[#2465DE] text-white' : 'bg-[#F1F5FC] text-[#526987] hover:bg-[#E4ECF8]'}`}
              >
                {type === 'all' ? 'Tất cả dạng' : `${TYPES[type].icon} ${TYPES[type].label}`}
              </button>
            ))}
          </div>
          <div className="flex flex-col gap-3 sm:flex-row">
            <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Tìm câu hỏi..." aria-label="Tìm câu hỏi" className={searchBox} />
            <button type="button" onClick={() => setDialog({ kind: 'form', question: null })} className={primaryBtn}>+ Thêm câu hỏi</button>
          </div>
        </div>

        {visible.length === 0 ? (
          <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192]">
            {questions.length ? 'Không tìm thấy câu hỏi.' : 'Bài này chưa có câu hỏi. Bấm "+ Thêm câu hỏi" để bắt đầu.'}
          </div>
        ) : (
          <ul className="grid gap-3">
            {visible.map((question) => {
              const index = questions.indexOf(question)
              const type = TYPES[question.type]
              return (
                <li key={question.key} className="flex flex-wrap items-center gap-4 rounded-2xl border border-[#E0EAF8] p-4 transition hover:shadow-md sm:p-5">
                  <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#EAF2FF] text-lg font-black text-[#2465DE]">{index + 1}</span>
                  <div className="min-w-0 flex-1">
                    <p className="line-clamp-2 text-base font-bold text-[#193456]">{plainText(question.prompt)}</p>
                    <div className="mt-2 flex flex-wrap gap-2 text-xs font-extrabold">
                      <span className={`rounded-full px-2.5 py-1 ${type.color}`}>{type.icon} {type.label}</span>
                      <span className="rounded-full bg-[#F1F5FC] px-2.5 py-1 text-[#526987]">{LEVELS[question.level]}</span>
                      <span className={`rounded-full px-2.5 py-1 ${REVIEWS[question.review].color}`}>{REVIEWS[question.review].label}</span>
                    </div>
                  </div>
                  <div className="flex shrink-0 gap-2">
                    <button type="button" onClick={() => setDialog({ kind: 'view', question })} className="rounded-xl bg-[#2465DE] px-4 py-2 text-sm font-bold text-white transition hover:bg-blue-700">Xem</button>
                    <button type="button" onClick={() => setDialog({ kind: 'form', question })} className="rounded-xl border border-[#D8E5F7] px-4 py-2 text-sm font-bold text-[#2465DE] transition hover:bg-[#F4F8FF]">Sửa</button>
                    <button type="button" onClick={() => remove(question)} className="rounded-xl border border-red-200 px-4 py-2 text-sm font-bold text-red-600 transition hover:bg-red-50">Xóa</button>
                  </div>
                </li>
              )
            })}
          </ul>
        )}
        <p className="mt-5 text-sm font-semibold text-[#91A2BA]">{note}</p>
      </section>

      {dialog?.kind === 'form' && <QuestionForm lessonTitle={lesson.title} initial={dialog.question} onSave={save} onCancel={close} />}
      {dialog?.kind === 'view' && (
        <QuestionView question={dialog.question} index={questions.indexOf(dialog.question)} onClose={close} onEdit={() => setDialog({ kind: 'form', question: dialog.question })} />
      )}
    </>
  )
}

/* ---------- Bước 2–3: chủ đề → bài học của một lớp ---------- */

function GradeBrowser({ grade, topicKey, lessonId, go }: {
  grade: number; topicKey: string | null; lessonId: string | null
  go: (next: { topic?: string; lesson?: string }) => void
}) {
  const option = GRADE_OPTIONS.find((item) => item.id === grade)
  const { lessons, loading, error, retry } = useGradeLessons(grade)
  // Câu hỏi theo từng bài; giữ ở đây để chuyển qua lại giữa các bài không bị mất.
  const [bank, setBank] = useState<Record<string, Question[]>>({})
  const [search, setSearch] = useState('')

  if (loading) return <div className="grid gap-4">{[0, 1, 2].map((i) => <div key={i} className="h-28 animate-pulse rounded-3xl bg-white" />)}</div>
  if (error) return (
    <div role="alert" className="rounded-3xl bg-red-50 p-8 text-center font-semibold text-red-600">
      {error} <button type="button" onClick={retry} className="ml-2 font-extrabold underline">Thử lại</button>
    </div>
  )

  const topics = groupTopics(lessons)
  const topicIndex = topics.findIndex((topic) => `${topic.seriesCode}:${topic.code}` === topicKey)
  const topic = topicIndex >= 0 ? topics[topicIndex] : null
  const lesson = topic?.lessons.find((item) => item.id === lessonId) ?? null
  const keyword = search.trim().toLocaleLowerCase('vi')
  const count = (id: string) => bank[id]?.length ?? 0

  /* Bước 4 */
  if (topic && lesson) {
    return (
      <LessonQuestions
        key={lesson.id} lesson={lesson} questions={bank[lesson.id] ?? []}
        setQuestions={(update) => setBank((current) => ({ ...current, [lesson.id]: update(current[lesson.id] ?? []) }))}
        subtitle={`Lớp ${grade} · ${topic.title}`} onBack={() => go({ topic: topicKey ?? undefined })}
      />
    )
  }

  /* Bước 3: bài học của chủ đề */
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
          {list.length === 0 ? (
            <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192]">Không tìm thấy bài học.</div>
          ) : (
            <ul className="grid gap-3">
              {list.map((item) => (
                <li key={item.id}>
                  <button type="button" onClick={() => { setSearch(''); go({ topic: topicKey ?? undefined, lesson: item.id }) }} className="flex w-full items-center gap-4 rounded-2xl border border-[#E0EAF8] p-4 text-left transition hover:-translate-y-0.5 hover:shadow-md sm:p-5">
                    <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#EAF2FF] text-lg font-black text-[#2465DE]">{item.lesson_number ?? '•'}</span>
                    <span className="min-w-0 flex-1 text-lg font-black text-[#193456]">{item.title}</span>
                    <span className="shrink-0 rounded-lg bg-[#F1F5FC] px-3 py-2 text-sm font-bold text-[#526987]">{count(item.id)} câu hỏi</span>
                    <span aria-hidden="true" className="text-xl text-[#91A2BA]">→</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
          <p className="mt-5 text-sm font-semibold text-[#91A2BA]">{note}</p>
        </section>
      </>
    )
  }

  /* Bước 2: chủ đề của lớp */
  const list = topics.filter((item) => !keyword || item.title.toLocaleLowerCase('vi').includes(keyword))
  return (
    <>
      <PageHeader icon={option?.icon ?? '📘'} iconBg={option?.color ?? 'bg-[#EAF2FF]'} title={`Câu hỏi Lớp ${grade}`} subtitle="Chọn chủ đề, rồi chọn bài để quản lý câu hỏi" back="← Danh sách lớp" onBack={() => go({ topic: '__grades__' })} />
      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
        <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <h2 className="text-xl font-black text-[#193456] sm:text-2xl">Chủ đề</h2>
          <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Tìm chủ đề..." aria-label="Tìm chủ đề" className={searchBox} />
        </div>
        {list.length === 0 ? (
          <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192]">{topics.length ? 'Không tìm thấy chủ đề.' : `Lớp ${grade} chưa có chủ đề.`}</div>
        ) : (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {list.map((item) => {
              const theme = TOPIC_THEMES[topics.indexOf(item) % TOPIC_THEMES.length]
              const questions = item.lessons.reduce((sum, l) => sum + count(l.id), 0)
              return (
                <article key={`${item.seriesCode}:${item.code}`} className="flex flex-col rounded-3xl border border-[#E0EAF8] p-5 transition hover:-translate-y-0.5 hover:shadow-md sm:p-6">
                  <div className={`flex h-16 w-16 items-center justify-center rounded-2xl text-3xl ${theme.theme}`}>{theme.icon}</div>
                  <h3 className="mt-4 flex-1 text-lg font-black leading-7 text-[#193456] sm:text-xl">{item.title}</h3>
                  <div className="mt-3 flex flex-wrap gap-2 text-sm font-bold text-[#526987]">
                    <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">{item.lessons[0]?.series_name}</span>
                    <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">{item.lessons.length} bài · {questions} câu hỏi</span>
                  </div>
                  <button type="button" onClick={() => { setSearch(''); go({ topic: `${item.seriesCode}:${item.code}` }) }} className="mt-5 rounded-xl bg-[#2465DE] px-4 py-3 font-extrabold text-white transition hover:bg-blue-700">
                    Xem bài học →
                  </button>
                </article>
              )
            })}
          </div>
        )}
        <p className="mt-5 text-sm font-semibold text-[#91A2BA]">{note}</p>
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
      {grade ? (
        <GradeBrowser key={grade} grade={grade} topicKey={params.get('topic')} lessonId={params.get('lesson')} go={go} />
      ) : (
        <>
          <header className="mb-7">
            <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">Quản lý câu hỏi</h1>
            <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-lg">Chọn lớp → chủ đề → bài học để soạn câu hỏi luyện tập.</p>
          </header>
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {GRADE_OPTIONS.map((option) => (
              <AdminGradeCard key={option.id} option={option} action="Xem chủ đề →" onOpen={() => setParams({ grade: String(option.id) })} />
            ))}
          </div>
        </>
      )}
    </div>
  )
}
