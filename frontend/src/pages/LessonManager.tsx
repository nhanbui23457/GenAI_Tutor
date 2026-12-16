import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { useSearchParams } from 'react-router-dom'
import AdminGradeCard from '../components/admin/AdminGradeCard'
import LessonContentEditor from '../components/admin/LessonContentEditor'
import LessonContent from '../components/LessonContent'
import { findCode, nextLessonCode, nextTopicCode } from '../lib/adminCodes'
import { api, apiUrl, errorMessage, type AdminLesson, type AdminTopic, type KnowledgeUnit, type SeriesCode, type StudySection } from '../lib/api'
import { GRADE_OPTIONS, isSupportedGrade } from '../lib/grades'
import { coverUrl, uploadLessonImage } from '../lib/upload'
import { TOPIC_THEMES, invalidateGradeLessons } from '../lib/useGradeLessons'

/*
 * Quản lý chủ đề: Lớp → Chủ đề → Bài học. Dữ liệu và mọi thay đổi đi qua API quản trị:
 * GET/POST/PATCH/DELETE /admin/topics, /admin/lessons (xóa = ẩn, khôi phục được), POST …/move (↑ ↓),
 * mã tự đặt theo kiểu bộ sách và báo trùng ngay (lib/adminCodes.ts), thứ tự 1…n không trùng,
 * nội dung bài content_md + ảnh bìa (POST /admin/uploads), mục tiêu kiến thức /lessons/:id/knowledge-units.
 * Lớp và chủ đề đang xem nằm trên URL (?grade=3&topic=<id>).
 */

const SERIES_NAMES: Record<SeriesCode, string> = { CD: 'Cánh Diều', CTST: 'Chân trời sáng tạo', KNTT: 'Kết nối tri thức' }
const input = 'w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 text-base font-medium text-[#193456] outline-none transition focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100'
const CODE_PATTERN = /^[A-Za-z0-9-]{1,40}$/
const searchBox = 'w-full rounded-2xl border border-[#D8E5F7] bg-[#F9FBFF] px-4 py-3 text-[#193456] outline-none transition placeholder:text-[#91A2BA] focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100 sm:w-72'
const primaryBtn = 'shrink-0 rounded-2xl bg-[#2465DE] px-5 py-3 font-extrabold text-white shadow-sm transition hover:bg-blue-700'
const backBtn = 'shrink-0 rounded-2xl border border-[#D8E5F7] bg-white px-5 py-3 font-extrabold text-[#2465DE] transition hover:bg-[#F4F8FF]'

/** Chủ đề trong bộ sách / bài trong chủ đề xếp theo thứ tự hiển thị (giống máy chủ). */
const byOrder = <T extends { sort_order: number; code: string }>(a: T, b: T) => a.sort_order - b.sort_order || a.code.localeCompare(b.code)

/** Liệt kê mã đã có, gọn trong một dòng. */
const codeList = (codes: string[]) => {
  const shown = codes.filter(Boolean)
  return shown.length > 24 ? `${shown.slice(0, 24).join(', ')}… (${shown.length} mã)` : shown.join(', ')
}

function OrderField({ label, value, max, noun, onChange }: { label: string; value: string; max: number; noun: string; onChange: (value: string) => void }) {
  return (
    <div className="grid content-start gap-2">
      <label className="grid gap-2 text-sm font-bold text-[#526987]">
        {label}
        <input type="number" min={1} value={value} onChange={(e) => onChange(e.target.value)} className={input} />
      </label>
      <span className="text-xs font-semibold text-[#7186A4]">Từ 1 đến {max} (số lớn hơn thì xếp cuối). Nhập số đã có thì {noun} chèn vào vị trí đó, các mục sau lùi xuống một bậc.</span>
    </div>
  )
}

function CodeHint({ taken, takenBy, existing, auto, onAuto }: { taken: boolean; takenBy: string; existing: string[]; auto: boolean; onAuto: () => void }) {
  return (
    <span className={`text-xs font-semibold ${taken ? 'text-red-600' : 'text-[#7186A4]'}`}>
      {taken ? `Mã này đã dùng cho ${takenBy}.` : auto ? 'Mã được đặt tự động, có thể sửa.' : 'Mã tự nhập.'}
      {!auto && <> <button type="button" onClick={onAuto} className="font-bold text-[#2465DE] underline">Dùng mã tự động</button></>}
      {existing.length > 0 && <span className="block text-[#91A2BA]">Mã đã có: {codeList(existing)}</span>}
    </span>
  )
}

/** Một dòng tóm tắt từ Markdown (bỏ ảnh, ký hiệu). */
const plainText = (markdown: string) => markdown
  .replace(/!\[[^\]]*\]\([^)]*\)/g, '')
  .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
  .replace(/[#>*_`|-]+/g, ' ')
  .replace(/\s+/g, ' ')
  .trim()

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

function FormFooter({ onCancel, label, busy, error }: { onCancel: () => void; label: string; busy: boolean; error: string }) {
  return (
    <>
      {error && <p role="alert" className="mt-4 rounded-xl bg-red-50 px-4 py-3 text-sm font-bold text-red-600">{error}</p>}
      <div className="mt-7 flex flex-col-reverse justify-end gap-3 sm:flex-row">
        <button type="button" onClick={onCancel} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#526987] transition hover:bg-[#F7F9FE]">Hủy</button>
        <button type="submit" disabled={busy} className="rounded-xl bg-[#2465DE] px-6 py-3 font-extrabold text-white transition hover:bg-blue-700 disabled:opacity-50">{busy ? 'Đang lưu…' : label}</button>
      </div>
    </>
  )
}

/** Chạy một thao tác lưu: hiện trạng thái đang lưu và lỗi từ máy chủ. */
function useSaving() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const run = async (action: () => Promise<void>) => {
    setBusy(true)
    setError('')
    try { await action() } catch (cause) { setError(errorMessage(cause)) } finally { setBusy(false) }
  }
  return { busy, error, setError, run }
}

/* ---------- Form chủ đề ---------- */

/** Bộ sách của lớp → mã ấn bản SGK (lấy từ chủ đề đã có), cần khi tạo chủ đề mới. */
type Edition = { series: SeriesCode; editionId: string }

function TopicForm({ initial, editions, topics, onSaved, onCancel }: {
  initial: AdminTopic | null; editions: Edition[]; topics: AdminTopic[]; onSaved: () => Promise<void>; onCancel: () => void
}) {
  const [title, setTitle] = useState(initial?.title ?? '')
  const [editionId, setEditionId] = useState(initial?.textbook_edition_id ?? editions[0]?.editionId ?? '')
  const sameEdition = topics.filter((t) => t.textbook_edition_id === editionId).sort(byOrder)
  // Mã và thứ tự tự điền theo bộ sách đang chọn; admin sửa tay thì giữ giá trị đã sửa.
  const [customCode, setCustomCode] = useState<string | null>(null)
  const code = customCode ?? nextTopicCode(sameEdition.map((t) => t.code))
  const taken = initial ? undefined : findCode(sameEdition, code)
  const position = initial ? sameEdition.findIndex((t) => t.id === initial.id) + 1 : sameEdition.length + 1
  const [customOrder, setCustomOrder] = useState<string | null>(null)
  const sortOrder = customOrder ?? String(position)
  const { busy, error, setError, run } = useSaving()

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!title.trim()) return setError('Hãy nhập tên chủ đề.')
    if (!initial && !CODE_PATTERN.test(code.trim())) return setError('Mã chủ đề chỉ gồm chữ không dấu, số và dấu gạch ngang (vd. A3, CD-T5).')
    if (taken) return setError(`Mã chủ đề "${taken.code}" đã dùng cho chủ đề "${taken.title}". Hãy chọn mã khác.`)
    const order = Math.max(1, Math.trunc(Number(sortOrder)) || position)
    void run(async () => {
      // Chỉ gửi thứ tự khi admin đổi, để lưu tên không làm xê dịch chủ đề.
      if (initial) await api.admin.updateTopic(initial.id, { title: title.trim(), ...(customOrder !== null && order !== position ? { sort_order: order } : {}) })
      else await api.admin.createTopic({ textbook_edition_id: editionId, code: code.trim(), title: title.trim(), sort_order: order })
      await onSaved()
    })
  }

  return (
    <Modal eyebrow={initial ? 'CẬP NHẬT' : 'TẠO MỚI'} title={initial ? 'Sửa chủ đề' : 'Thêm chủ đề'} onClose={onCancel}>
      <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
        <label className="grid gap-2 text-sm font-bold text-[#526987] sm:col-span-2">
          Tên chủ đề
          <input required autoFocus value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} placeholder="Ví dụ: Máy tính và em" className={input} />
        </label>
        {!initial && <>
          <div className="grid content-start gap-2">
            <label className="grid gap-2 text-sm font-bold text-[#526987]">
              Mã chủ đề
              <input required value={code} maxLength={40} onChange={(e) => setCustomCode(e.target.value)} placeholder="Ví dụ: A3" aria-invalid={!!taken} className={`${input} ${taken ? 'border-red-400' : ''}`} />
            </label>
            <CodeHint taken={!!taken} takenBy={`chủ đề "${taken?.title}"`} existing={sameEdition.map((t) => t.code)} auto={customCode === null} onAuto={() => setCustomCode(null)} />
          </div>
          <label className="grid content-start gap-2 text-sm font-bold text-[#526987]">
            Bộ sách
            <select value={editionId} onChange={(e) => { setEditionId(e.target.value); setCustomOrder(null) }} className={input}>
              {editions.map((edition) => <option key={edition.editionId} value={edition.editionId}>{SERIES_NAMES[edition.series]}</option>)}
            </select>
          </label>
        </>}
        <OrderField label="Thứ tự hiển thị" value={sortOrder} max={initial ? sameEdition.length : sameEdition.length + 1} noun={initial ? 'chủ đề' : 'chủ đề mới'} onChange={setCustomOrder} />
        <div className="sm:col-span-2"><FormFooter onCancel={onCancel} label="Lưu chủ đề" busy={busy} error={error} /></div>
      </form>
    </Modal>
  )
}

/* ---------- Form bài học ---------- */

function LessonForm({ topic, initial, topicLessons, editionLessons, onSaved, onCancel }: {
  topic: AdminTopic; initial: AdminLesson | null; topicLessons: AdminLesson[]; editionLessons: AdminLesson[]
  onSaved: () => Promise<void>; onCancel: () => void
}) {
  // Mã bài mới tự đặt theo kiểu của bộ sách; admin sửa tay thì giữ giá trị đã sửa.
  const [customCode, setCustomCode] = useState<string | null>(initial ? initial.code : null)
  const code = customCode ?? nextLessonCode(topic.code, topicLessons.map((l) => l.code), editionLessons.map((l) => l.code))
  const taken = initial ? undefined : findCode(editionLessons, code)
  const takenTopic = taken && taken.curriculum_topic_id !== topic.id ? ` (chủ đề ${taken.topic_code || 'khác'})` : ''
  const [title, setTitle] = useState(initial?.title ?? '')
  const position = initial ? topicLessons.findIndex((l) => l.id === initial.id) + 1 : topicLessons.length + 1
  const [customOrder, setCustomOrder] = useState<string | null>(null)
  const sortOrder = customOrder ?? String(position)
  const [content, setContent] = useState(initial?.content_md ?? '')
  const [sourceState, setSourceState] = useState<{ code: string; loading: boolean; sections: StudySection[]; error: string; loaded: boolean }>({ code: '', loading: false, sections: [], error: '', loaded: false })
  const [cover, setCover] = useState<{ path: string | null; url: string | null }>({ path: initial?.cover_image_path ?? null, url: coverUrl(initial?.cover_image_path ?? null) })
  const [coverBusy, setCoverBusy] = useState(false)
  const { busy, error, setError, run } = useSaving()

  const dirty = title !== (initial?.title ?? '') || content !== (initial?.content_md ?? '') || cover.path !== (initial?.cover_image_path ?? null) || (!initial && customCode !== null) || customOrder !== null
  const cancel = () => { if (!dirty || window.confirm('Bỏ các thay đổi chưa lưu?')) onCancel() }

  useEffect(() => {
    const lessonCode = code.trim()
    if (!CODE_PATTERN.test(lessonCode)) return
    const controller = new AbortController()
    const timer = window.setTimeout(() => {
      api.studyLesson(topic.grade_level, topic.series_code, lessonCode, controller.signal)
        .then((study) => {
          if (!controller.signal.aborted) setSourceState({ code: lessonCode, loading: false, sections: study.sections, error: '', loaded: true })
        })
        .catch((cause) => {
          if (!controller.signal.aborted) setSourceState({ code: lessonCode, loading: false, sections: [], error: errorMessage(cause), loaded: true })
        })
    }, 300)
    return () => { window.clearTimeout(timer); controller.abort() }
  }, [code, topic.grade_level, topic.series_code])

  function insertSource(section: StudySection) {
    const pages = section.page_start
      ? `, tr. ${section.page_start}${section.page_end && section.page_end !== section.page_start ? `–${section.page_end}` : ''}`
      : ''
    const block = `## ${section.title || 'Nội dung tham khảo'}\n\n${section.content.trim()}\n\n> Nguồn: ${section.source_title}${pages}`
    setContent((current) => `${current.trimEnd()}${current.trim() ? '\n\n' : ''}${block}\n`)
  }
  const sourceMatchesCode = sourceState.code === code.trim()

  async function chooseCover(file: File | undefined) {
    if (!file) return
    setCoverBusy(true)
    setError('')
    try { setCover(await uploadLessonImage(file)) } catch (cause) { setError(errorMessage(cause)) } finally { setCoverBusy(false) }
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!title.trim()) return setError('Hãy nhập tên bài học.')
    if (!initial && !CODE_PATTERN.test(code.trim())) return setError('Mã bài chỉ gồm chữ không dấu, số và dấu gạch ngang (vd. A3-B2).')
    if (taken) return setError(`Mã bài "${taken.code}" đã dùng cho bài "${taken.title}"${takenTopic}. Hãy chọn mã khác.`)
    const order = Math.max(1, Math.trunc(Number(sortOrder)) || position)
    const body = { title: title.trim(), content_md: content.trim() || null, cover_image_path: cover.path }
    void run(async () => {
      // Chỉ gửi thứ tự khi admin đổi, để sửa nội dung không làm xê dịch bài.
      if (initial) await api.admin.updateLesson(initial.id, { ...body, ...(customOrder !== null && order !== position ? { sort_order: order } : {}) })
      else await api.admin.createLesson({ curriculum_topic_id: topic.id, code: code.trim(), sort_order: order, ...body })
      await onSaved()
    })
  }

  return (
    <Modal eyebrow={topic.title} title={initial ? 'Sửa bài học' : 'Thêm bài học'} onClose={cancel} size="max-w-7xl">
      <form onSubmit={submit} className="grid gap-4 sm:grid-cols-[200px_1fr_200px]">
        <div className="grid content-start gap-2">
          <label className="grid gap-2 text-sm font-bold text-[#526987]">
            Mã bài
            <input required value={code} maxLength={40} disabled={!!initial} onChange={(e) => setCustomCode(e.target.value)} placeholder="A3-B1" aria-invalid={!!taken} className={`${input} disabled:bg-[#F1F5FC] disabled:text-[#8DA0BC] ${taken ? 'border-red-400' : ''}`} />
          </label>
          {!initial && <CodeHint taken={!!taken} takenBy={`bài "${taken?.title}"${takenTopic}`} existing={topicLessons.map((l) => l.code)} auto={customCode === null} onAuto={() => setCustomCode(null)} />}
        </div>
        <label className="grid content-start gap-2 text-sm font-bold text-[#526987]">
          Tên bài học
          <input required autoFocus value={title} maxLength={200} onChange={(e) => setTitle(e.target.value)} placeholder="Ví dụ: Bài 1. Các bộ phận của máy tính" className={input} />
        </label>
        <OrderField label="Thứ tự trong chủ đề" value={sortOrder} max={initial ? topicLessons.length : topicLessons.length + 1} noun={initial ? 'bài' : 'bài mới'} onChange={setCustomOrder} />

        <div className="grid gap-2 sm:col-span-3">
          <p className="text-sm font-bold text-[#526987]">Ảnh bìa</p>
          <div className="flex flex-wrap items-center gap-3">
            {cover.url ? <img src={apiUrl(cover.url)} alt="Ảnh bìa bài học" className="h-24 w-40 rounded-xl border border-[#E0EAF8] object-cover" /> : <span className="flex h-24 w-40 items-center justify-center rounded-xl border-2 border-dashed border-[#D8E5F7] text-3xl" aria-hidden="true">🖼️</span>}
            <label className="cursor-pointer rounded-xl border border-[#D8E5F7] px-4 py-2.5 text-sm font-bold text-[#2465DE] hover:bg-[#F4F8FF]">
              <input type="file" accept="image/png,image/jpeg,image/webp" className="sr-only" disabled={coverBusy} onChange={(e) => { void chooseCover(e.target.files?.[0]); e.target.value = '' }} />
              {coverBusy ? 'Đang tải ảnh…' : cover.url ? 'Đổi ảnh' : 'Chọn ảnh (PNG, JPG, WEBP ≤ 2 MB)'}
            </label>
            {cover.path && <button type="button" onClick={() => setCover({ path: null, url: null })} className="text-sm font-bold text-red-600 hover:underline">Bỏ ảnh bìa</button>}
          </div>
        </div>

        <div className="grid gap-3 sm:col-span-3">
          <p className="text-sm font-bold text-[#526987]">Soạn bài và tham khảo nguồn <span className="font-semibold text-[#91A2BA]">· nội dung bên trái là bản học sinh sẽ thấy; nguồn chỉ được thêm khi bấm chọn</span></p>
          <div className="grid items-stretch gap-4 xl:grid-cols-[minmax(0,1.65fr)_minmax(300px,0.85fr)]">
            <div className="h-[680px]">
              <LessonContentEditor fillHeight value={content} onChange={setContent} onUploadImage={async (file) => (await uploadLessonImage(file)).url} />
            </div>
            <aside className="flex h-[680px] min-h-0 flex-col overflow-hidden rounded-2xl border border-[#D8E5F7] bg-[#F9FBFF]">
              <div className="border-b border-[#D8E5F7] bg-white px-4 py-3">
                <h3 className="font-black text-[#193456]">📚 Tài liệu tham khảo</h3>
              </div>
              <div className="min-h-0 flex-1 space-y-3 overflow-y-auto p-3">
                {!CODE_PATTERN.test(code.trim())
                  ? <p className="rounded-xl bg-white p-4 text-sm text-[#7186A4]">Nhập mã bài hợp lệ để tìm tài liệu cùng lớp và bộ sách.</p>
                  : !sourceMatchesCode || sourceState.loading
                    ? <div className="animate-pulse rounded-xl bg-white p-4 text-sm font-semibold text-[#7186A4]">Đang tìm đoạn trích của bài…</div>
                    : sourceState.error
                      ? <div role="status" className="rounded-xl bg-amber-50 p-4 text-sm leading-5 text-amber-800">Chưa tải được tài liệu cho mã bài này. Có thể bài chưa có trong danh mục nguồn đã duyệt.</div>
                      : sourceState.sections.length === 0
                        ? <p className="rounded-xl bg-white p-4 text-sm leading-5 text-[#7186A4]">{sourceState.loaded ? 'Chưa có đoạn trích đã duyệt khớp mã bài này.' : 'Nhập mã bài để tìm tài liệu.'}</p>
                        : [...sourceState.sections]
                          .sort((a, b) => (a.source_title || '').localeCompare(b.source_title || '', 'vi') || (a.page_start ?? Number.MAX_SAFE_INTEGER) - (b.page_start ?? Number.MAX_SAFE_INTEGER) || a.title.localeCompare(b.title, 'vi'))
                          .map((section) => (
                            <article key={section.id} className="rounded-xl border border-[#E5ECF7] bg-white p-3">
                              <div className="flex items-start justify-between gap-2">
                                <div className="min-w-0">
                                  <p className="font-extrabold leading-5 text-[#193456]">{section.title || 'Đoạn trích'}</p>
                                  <p className="mt-1 text-xs font-semibold text-[#7186A4]">{section.source_title} · {section.page_start ? `tr. ${section.page_start}${section.page_end && section.page_end !== section.page_start ? `–${section.page_end}` : ''}` : 'chưa rõ trang'}</p>
                                </div>
                                <span className="shrink-0 rounded-full bg-[#EEF4FF] px-2 py-1 text-[10px] font-extrabold uppercase text-[#426DAF]">{section.content_type === 'theory' ? 'Lý thuyết' : 'Tóm tắt'}</span>
                              </div>
                              <p className="mt-3 line-clamp-6 whitespace-pre-wrap text-sm leading-6 text-[#526987]">{section.content}</p>
                              <button type="button" onClick={() => insertSource(section)} className="mt-3 rounded-lg border border-[#C9D9F1] px-3 py-2 text-xs font-extrabold text-[#2465DE] transition hover:bg-[#F4F8FF]">Chèn đoạn trích vào cuối bài</button>
                            </article>
                          ))}
              </div>
            </aside>
          </div>
        </div>
        <div className="sm:col-span-3"><FormFooter onCancel={cancel} label="Lưu bài học" busy={busy} error={error} /></div>
      </form>
    </Modal>
  )
}

/* ---------- Xem bài ---------- */

function LessonView({ lesson, onEdit, onClose }: { lesson: AdminLesson; onEdit: () => void; onClose: () => void }) {
  const [state, setState] = useState<{ units: KnowledgeUnit[]; error: string } | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    api.knowledgeUnits(lesson.id, controller.signal)
      .then((units) => { if (!controller.signal.aborted) setState({ units, error: '' }) })
      .catch((cause) => { if (!controller.signal.aborted) setState({ units: [], error: errorMessage(cause) }) })
    return () => controller.abort()
  }, [lesson.id])

  const cover = coverUrl(lesson.cover_image_path)
  return (
    <Modal eyebrow={`NỘI DUNG BÀI · ${lesson.code}`} title={lesson.title} onClose={onClose} size="max-w-3xl">
      <div className="grid max-h-[65vh] gap-4 overflow-y-auto pr-1">
        {cover && <img src={apiUrl(cover)} alt="Ảnh bìa bài học" className="max-h-64 w-full rounded-2xl object-cover" />}
        {lesson.content_md?.trim()
          ? <section className="rounded-2xl border border-[#E0EAF8] p-5 sm:p-6"><LessonContent content={lesson.content_md} /></section>
          : <p className="rounded-2xl bg-[#F7F9FE] p-4 font-semibold text-[#5A7192]">Bài này chưa có nội dung giáo viên soạn. Bấm "Sửa bài học" để thêm.</p>}

        <h3 className="mt-2 text-base font-black text-[#193456]">🎯 Mục tiêu kiến thức</h3>
        {!state ? <div className="h-20 animate-pulse rounded-2xl bg-[#F1F5FC]" />
          : state.error ? <p role="alert" className="rounded-2xl bg-red-50 p-4 font-semibold text-red-600">{state.error}</p>
            : state.units.length === 0 ? <p className="rounded-2xl bg-[#F7F9FE] p-4 font-semibold text-[#5A7192]">Bài này chưa gắn đơn vị kiến thức nào.</p>
              : state.units.map((unit) => (
                <section key={unit.id} className="rounded-2xl border border-[#E0EAF8] p-4">
                  <p className="text-base font-black text-[#193456]">{unit.title}</p>
                  <p className="mt-1 text-base text-[#526987]">{unit.learning_objective}</p>
                </section>
              ))}
      </div>
      <div className="mt-6 flex justify-end">
        <button type="button" onClick={onEdit} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#2465DE] transition hover:bg-[#F4F8FF]">Sửa bài học</button>
      </div>
    </Modal>
  )
}

/* ---------- Bước 2 + 3 ---------- */

type Dialog =
  | { kind: 'topic'; topic: AdminTopic | null }
  | { kind: 'lesson'; lesson: AdminLesson | null }
  | { kind: 'view'; lesson: AdminLesson }
  | null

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

function HiddenBadge() {
  return <span className="ml-2 rounded-full bg-slate-200 px-2 py-0.5 align-middle text-xs font-extrabold text-slate-600">Đã ẩn</span>
}

function GradeBoard({ grade, topicId, openTopic, onBackToGrades }: {
  grade: number; topicId: string | null; openTopic: (id: string | null) => void; onBackToGrades: () => void
}) {
  const option = GRADE_OPTIONS.find((item) => item.id === grade)
  const [data, setData] = useState<{ topics: AdminTopic[]; lessons: AdminLesson[] } | null>(null)
  const [loadError, setLoadError] = useState('')
  const [series, setSeries] = useState<SeriesCode | 'all'>('all')
  const [search, setSearch] = useState('')
  const [showHidden, setShowHidden] = useState(false)
  const [dialog, setDialog] = useState<Dialog>(null)
  const [actionError, setActionError] = useState('')

  const fetchData = useCallback(async () => {
    const [topics, lessons] = await Promise.all([api.admin.topics(), api.admin.lessons(grade)])
    return { topics: topics.filter((t) => t.grade_level === grade), lessons }
  }, [grade])
  const load = useCallback(async () => {
    setData(await fetchData())
    setLoadError('')
  }, [fetchData])

  useEffect(() => {
    let alive = true
    fetchData()
      .then((result) => { if (alive) { setData(result); setLoadError('') } })
      .catch((cause) => { if (alive) setLoadError(errorMessage(cause)) })
    return () => { alive = false }
  }, [fetchData])

  // Sau khi lưu: tải lại dữ liệu quản trị và xóa cache danh sách bài phía học sinh.
  const saved = async () => {
    invalidateGradeLessons(grade)
    await load()
    setDialog(null)
  }

  async function act(action: () => Promise<unknown>, confirmText?: string) {
    if (confirmText && !window.confirm(confirmText)) return
    setActionError('')
    try { await action(); invalidateGradeLessons(grade); await load() } catch (cause) { setActionError(errorMessage(cause)) }
  }

  if (loadError) return (
    <div role="alert" className="rounded-3xl bg-red-50 p-8 text-center font-semibold text-red-600">
      {loadError} <button type="button" onClick={() => void load().catch((c) => setLoadError(errorMessage(c)))} className="ml-2 font-extrabold underline">Thử lại</button>
    </div>
  )
  if (!data) return <div className="grid gap-4">{[0, 1, 2].map((i) => <div key={i} className="h-28 animate-pulse rounded-3xl bg-white" />)}</div>

  const editions: Edition[] = [...new Map(data.topics.map((t) => [t.series_code, { series: t.series_code, editionId: t.textbook_edition_id }])).values()]
  const keyword = search.trim().toLocaleLowerCase('vi')
  const matches = (text: string) => !keyword || text.toLocaleLowerCase('vi').includes(keyword)
  const lessonsOf = (topic: AdminTopic) => data.lessons.filter((l) => l.curriculum_topic_id === topic.id).sort(byOrder)
  const editionOf = (topic: AdminTopic) => new Set(data.topics.filter((t) => t.textbook_edition_id === topic.textbook_edition_id).map((t) => t.id))
  const lessonsInEdition = (topic: AdminTopic) => { const ids = editionOf(topic); return data.lessons.filter((l) => ids.has(l.curriculum_topic_id)) }
  // Nút ↑ ↓ đổi chỗ với mục đang hiện liền kề (mục đã ẩn thì với mục liền kề bất kỳ), giống máy chủ.
  const canMove = <T extends { id: string; is_active: boolean }>(list: T[], item: T, step: -1 | 1) => {
    const index = list.findIndex((other) => other.id === item.id)
    return list.some((other, i) => (step < 0 ? i < index : i > index) && (other.is_active || !item.is_active))
  }
  const current = data.topics.find((t) => t.id === topicId) ?? null
  const errorBox = actionError && <p role="alert" className="mb-4 rounded-2xl bg-red-50 px-4 py-3 font-semibold text-red-600">{actionError}</p>

  const dialogs = <>
    {dialog?.kind === 'topic' && <TopicForm initial={dialog.topic} editions={editions} topics={data.topics} onSaved={saved} onCancel={() => setDialog(null)} />}
    {dialog?.kind === 'lesson' && current && <LessonForm topic={current} initial={dialog.lesson} topicLessons={lessonsOf(current)} editionLessons={lessonsInEdition(current)} onSaved={saved} onCancel={() => setDialog(null)} />}
    {dialog?.kind === 'view' && <LessonView lesson={dialog.lesson} onClose={() => setDialog(null)} onEdit={() => setDialog({ kind: 'lesson', lesson: dialog.lesson })} />}
  </>

  /* ----- Bước 3: bài học của một chủ đề ----- */
  if (current) {
    const index = data.topics.indexOf(current)
    const theme = TOPIC_THEMES[index % TOPIC_THEMES.length]
    const lessons = lessonsOf(current).filter((l) => (showHidden || l.is_active) && matches(`${l.code} ${l.title}`))
    return (
      <>
        <PageHeader icon={theme.icon} iconBg={theme.theme} title={current.title}
          subtitle={`Lớp ${grade} · ${SERIES_NAMES[current.series_code]} · ${lessonsOf(current).filter((l) => l.is_active).length} bài học${current.is_active ? '' : ' · chủ đề đang ẩn'}`}
          back="← Danh sách chủ đề" onBack={() => { setSearch(''); openTopic(null) }} />
        {errorBox}
        <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
          <div className="mb-6 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
            <label className="flex items-center gap-2 text-sm font-bold text-[#526987]">
              <input type="checkbox" checked={showHidden} onChange={(e) => setShowHidden(e.target.checked)} /> Hiện cả bài đã ẩn
            </label>
            <div className="flex flex-col gap-3 sm:flex-row">
              <input type="search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Tìm bài học..." aria-label="Tìm bài học" className={searchBox} />
              <button type="button" onClick={() => setDialog({ kind: 'lesson', lesson: null })} className={primaryBtn}>+ Thêm bài học</button>
            </div>
          </div>

          {lessons.length === 0 ? (
            <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192]">{keyword ? 'Không tìm thấy bài học.' : 'Chủ đề này chưa có bài học. Bấm "+ Thêm bài học" để bắt đầu.'}</div>
          ) : (
            <ul className="grid gap-3">
              {lessons.map((lesson) => (
                <li key={lesson.id} className={`flex flex-wrap items-center gap-4 rounded-2xl border p-4 transition hover:shadow-md sm:p-5 ${lesson.is_active ? 'border-[#E0EAF8]' : 'border-dashed border-slate-300 bg-[#FAFBFE]'}`}>
                  {lesson.cover_image_path
                    ? <img src={apiUrl(coverUrl(lesson.cover_image_path) as string)} alt="" className="h-12 w-16 shrink-0 rounded-xl object-cover" />
                    : <span className="flex h-12 w-16 shrink-0 items-center justify-center rounded-2xl bg-[#EAF2FF] text-sm font-black text-[#2465DE]">{lesson.code}</span>}
                  <div className="min-w-0 flex-1">
                    <p className="text-lg font-black text-[#193456]">{lesson.title}{!lesson.is_active && <HiddenBadge />}</p>
                    <p className="mt-0.5 line-clamp-1 text-sm text-[#5A7192]">{lesson.content_md?.trim() ? plainText(lesson.content_md) : <span className="text-[#91A2BA]">Chưa có nội dung soạn</span>}</p>
                  </div>
                  <div className="flex shrink-0 gap-2">
                    <div className="flex items-center gap-1" role="group" aria-label={`Thứ tự bài ${lesson.title}`}>
                      <span className="rounded-lg bg-[#F1F5FC] px-2 py-2 text-xs font-extrabold text-[#526987]" title="Thứ tự trong chủ đề">#{lessonsOf(current).indexOf(lesson) + 1}</span>
                      <button type="button" aria-label={`Đưa bài ${lesson.title} lên`} title="Đưa lên" disabled={!canMove(lessonsOf(current), lesson, -1)} onClick={() => void act(() => api.admin.moveLesson(lesson.id, 'up'))} className="rounded-lg border border-[#D8E5F7] px-2.5 py-2 text-sm font-bold text-[#2465DE] transition hover:bg-[#F4F8FF] disabled:opacity-30">↑</button>
                      <button type="button" aria-label={`Đưa bài ${lesson.title} xuống`} title="Đưa xuống" disabled={!canMove(lessonsOf(current), lesson, 1)} onClick={() => void act(() => api.admin.moveLesson(lesson.id, 'down'))} className="rounded-lg border border-[#D8E5F7] px-2.5 py-2 text-sm font-bold text-[#2465DE] transition hover:bg-[#F4F8FF] disabled:opacity-30">↓</button>
                    </div>
                    <button type="button" onClick={() => setDialog({ kind: 'view', lesson })} className="rounded-xl bg-[#2465DE] px-4 py-2 text-sm font-bold text-white transition hover:bg-blue-700">Xem</button>
                    <button type="button" onClick={() => setDialog({ kind: 'lesson', lesson })} className="rounded-xl border border-[#D8E5F7] px-4 py-2 text-sm font-bold text-[#2465DE] transition hover:bg-[#F4F8FF]">Sửa</button>
                    {lesson.is_active
                      ? <button type="button" onClick={() => void act(() => api.admin.deleteLesson(lesson.id), `Ẩn bài "${lesson.title}"? Học sinh sẽ không thấy bài này nữa (khôi phục được).`)} className="rounded-xl border border-red-200 px-4 py-2 text-sm font-bold text-red-600 transition hover:bg-red-50">Ẩn</button>
                      : <button type="button" onClick={() => void act(() => api.admin.updateLesson(lesson.id, { is_active: true }))} className="rounded-xl border border-emerald-200 px-4 py-2 text-sm font-bold text-emerald-700 transition hover:bg-emerald-50">Khôi phục</button>}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
        {dialogs}
      </>
    )
  }

  /* ----- Bước 2: chủ đề của lớp ----- */
  const visible = data.topics
    .filter((t) => (series === 'all' || t.series_code === series) && (showHidden || t.is_active) && matches(`${t.code} ${t.title}`))
    .sort((a, b) => a.series_code.localeCompare(b.series_code) || a.sort_order - b.sort_order || a.code.localeCompare(b.code))
  const activeLessons = data.lessons.filter((l) => l.is_active).length

  return (
    <>
      <PageHeader icon={option?.icon ?? '📘'} iconBg={option?.color ?? 'bg-[#EAF2FF]'} title={`Chủ đề Lớp ${grade}`}
        subtitle={`${data.topics.filter((t) => t.is_active).length} chủ đề · ${activeLessons} bài học`} back="← Danh sách lớp" onBack={onBackToGrades} />
      {errorBox}
      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
        <div className="mb-6 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Lọc theo bộ sách">
            {(['all', ...editions.map((e) => e.series)] as const).map((code) => (
              <button key={code} type="button" onClick={() => setSeries(code)} aria-pressed={series === code}
                className={`rounded-full px-4 py-2 text-sm font-bold transition ${series === code ? 'bg-[#2465DE] text-white' : 'bg-[#F1F5FC] text-[#526987] hover:bg-[#E4ECF8]'}`}>
                {code === 'all' ? 'Tất cả bộ sách' : SERIES_NAMES[code]}
              </button>
            ))}
            <label className="ml-2 flex items-center gap-2 text-sm font-bold text-[#526987]">
              <input type="checkbox" checked={showHidden} onChange={(e) => setShowHidden(e.target.checked)} /> Hiện cả mục đã ẩn
            </label>
          </div>
          <div className="flex flex-col gap-3 sm:flex-row">
            <input type="search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Tìm chủ đề..." aria-label="Tìm chủ đề" className={searchBox} />
            <button type="button" onClick={() => setDialog({ kind: 'topic', topic: null })} disabled={!editions.length} className={`${primaryBtn} disabled:opacity-50`} title={editions.length ? undefined : 'Lớp này chưa có bộ sách nào trong hệ thống'}>+ Thêm chủ đề</button>
          </div>
        </div>

        {visible.length === 0 ? (
          <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192]">{data.topics.length ? 'Không tìm thấy chủ đề.' : `Lớp ${grade} chưa có chủ đề.`}</div>
        ) : (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {visible.map((topic) => {
              const theme = TOPIC_THEMES[data.topics.indexOf(topic) % TOPIC_THEMES.length]
              const count = lessonsOf(topic).filter((l) => l.is_active).length
              const siblings = data.topics.filter((t) => t.textbook_edition_id === topic.textbook_edition_id).sort(byOrder)
              return (
                <article key={topic.id} className={`flex flex-col rounded-3xl border p-5 transition hover:-translate-y-0.5 hover:shadow-md sm:p-6 ${topic.is_active ? 'border-[#E0EAF8]' : 'border-dashed border-slate-300 bg-[#FAFBFE]'}`}>
                  <div className={`flex h-16 w-16 items-center justify-center rounded-2xl text-3xl ${theme.theme} ${topic.is_active ? '' : 'grayscale'}`}>{theme.icon}</div>
                  <h3 className="mt-4 flex-1 text-lg font-black leading-7 text-[#193456] sm:text-xl">{topic.title}{!topic.is_active && <HiddenBadge />}</h3>
                  <div className="mt-3 flex flex-wrap gap-2 text-sm font-bold text-[#526987]">
                    <span className="flex items-center gap-1 rounded-lg bg-[#F1F5FC] py-1 pl-3 pr-1" role="group" aria-label={`Thứ tự chủ đề ${topic.title}`}>
                      <span title="Thứ tự trong bộ sách">#{siblings.indexOf(topic) + 1}</span>
                      <button type="button" aria-label={`Đưa chủ đề ${topic.title} lên`} title="Đưa lên" disabled={!canMove(siblings, topic, -1)} onClick={() => void act(() => api.admin.moveTopic(topic.id, 'up'))} className="rounded-md px-1.5 py-1 text-[#2465DE] transition hover:bg-white disabled:opacity-30">↑</button>
                      <button type="button" aria-label={`Đưa chủ đề ${topic.title} xuống`} title="Đưa xuống" disabled={!canMove(siblings, topic, 1)} onClick={() => void act(() => api.admin.moveTopic(topic.id, 'down'))} className="rounded-md px-1.5 py-1 text-[#2465DE] transition hover:bg-white disabled:opacity-30">↓</button>
                    </span>
                    <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">{topic.code}</span>
                    <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">{SERIES_NAMES[topic.series_code]}</span>
                    <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">{count} bài học</span>
                  </div>
                  <div className="mt-5 flex gap-2 border-t border-[#E8EFF9] pt-4">
                    <button type="button" onClick={() => { setSearch(''); openTopic(topic.id) }} className="flex-1 rounded-xl bg-[#2465DE] px-3 py-3 text-sm font-extrabold text-white transition hover:bg-blue-700 sm:text-base">Xem bài học →</button>
                    <button type="button" onClick={() => setDialog({ kind: 'topic', topic })} className="rounded-xl border border-[#D8E5F7] px-3 py-3 text-sm font-bold text-[#2465DE] transition hover:bg-[#F4F8FF] sm:text-base">Sửa</button>
                    {topic.is_active
                      ? <button type="button" onClick={() => void act(() => api.admin.deleteTopic(topic.id), `Ẩn chủ đề "${topic.title}"? Các bài trong chủ đề cũng không hiện với học sinh nữa (khôi phục được).`)} className="rounded-xl border border-red-200 px-3 py-3 text-sm font-bold text-red-600 transition hover:bg-red-50 sm:text-base">Ẩn</button>
                      : <button type="button" onClick={() => void act(() => api.admin.updateTopic(topic.id, { is_active: true }))} className="rounded-xl border border-emerald-200 px-3 py-3 text-sm font-bold text-emerald-700 transition hover:bg-emerald-50 sm:text-base">Khôi phục</button>}
                  </div>
                </article>
              )
            })}
          </div>
        )}
      </section>
      {dialogs}
    </>
  )
}

export default function LessonManager() {
  const [params, setParams] = useSearchParams()
  const gradeParam = params.get('grade')
  const grade = isSupportedGrade(gradeParam) ? Number(gradeParam) : null

  return (
    <div className="min-h-screen w-full bg-[#F3F7FE] px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
      {grade ? (
        <GradeBoard key={grade} grade={grade} topicId={params.get('topic')} onBackToGrades={() => setParams({})}
          openTopic={(id) => setParams(id ? { grade: String(grade), topic: id } : { grade: String(grade) })} />
      ) : (
        <>
          <header className="mb-7">
            <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">Quản lý chủ đề</h1>
            <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-lg">Chọn một lớp để quản lý chủ đề và bài học của lớp đó.</p>
          </header>
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-3">
            {GRADE_OPTIONS.map((option) => (
              <AdminGradeCard key={option.id} option={option} action="Xem chủ đề →" onOpen={() => setParams({ grade: String(option.id) })} />
            ))}
          </div>
        </>
      )}
    </div>
  )
}
