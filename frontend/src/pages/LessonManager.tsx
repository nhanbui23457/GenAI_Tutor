import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api, errorMessage, type KnowledgeUnit, type LessonCatalogItem } from '../lib/api'
import { GRADE_OPTIONS, isSupportedGrade } from '../lib/grades'
import { TOPIC_THEMES, groupTopics, useGradeLessons } from '../lib/useGradeLessons'
import LessonContent from '../components/LessonContent'
import LessonContentEditor from '../components/admin/LessonContentEditor'
import AdminGradeCard from '../components/admin/AdminGradeCard'

/*
 * Quản lý chủ đề: bước 1 chọn lớp, bước 2 danh sách chủ đề của lớp,
 * bước 3 bài học của một chủ đề (xem nội dung, thêm, sửa, xóa).
 * Danh sách ban đầu và nội dung bài (đơn vị kiến thức) lấy thật từ Backend.
 * Backend chưa có API thêm/sửa/xóa nên mọi thay đổi chỉ nằm trên giao diện.
 * Lớp và chủ đề đang chọn nằm trên URL (?grade=3&topic=…) để tải lại trang vẫn đúng chỗ.
 */

type Lesson = {
  key: string
  /** UUID bài thật trên Backend; null với bài mới thêm trên giao diện. */
  backendId: string | null
  number: number | null
  title: string
  content: string
}
type Topic = { key: string; title: string; seriesName: string; lessons: Lesson[] }

const input = 'w-full rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 text-base font-medium text-[#193456] outline-none transition focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100'
let localId = 0
const newKey = () => `local-${++localId}`

function toTopics(lessons: LessonCatalogItem[]): Topic[] {
  return groupTopics(lessons).map((topic) => ({
    key: `${topic.seriesCode}:${topic.code}`,
    title: topic.title,
    seriesName: topic.lessons[0]?.series_name ?? '',
    lessons: topic.lessons.map((lesson) => ({
      key: lesson.id, backendId: lesson.id, number: lesson.lesson_number, title: lesson.title, content: '',
    })),
  }))
}

/** Bỏ ký hiệu Markdown để hiện một dòng tóm tắt trong danh sách. */
const plainText = (markdown: string) => markdown
  .replace(/!\[[^\]]*\]\([^)]*\)/g, '')
  .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
  .replace(/[#>*_`|-]+/g, ' ')
  .replace(/\s+/g, ' ')
  .trim()

const lessonName = (lesson: Lesson) =>
  lesson.number == null || /^\s*bài\s*\d+/i.test(lesson.title) ? lesson.title : `Bài ${lesson.number}. ${lesson.title}`

/* ---------- Khung cửa sổ nổi dùng chung ---------- */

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
          <div>
            <p className="text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">{eyebrow}</p>
            <h2 className="mt-1 text-2xl font-black text-[#193456]">{title}</h2>
          </div>
          <button type="button" onClick={onClose} aria-label="Đóng" className="shrink-0 rounded-xl bg-[#F1F5FC] px-3 py-2 font-bold text-[#5A7192] transition hover:bg-[#E4ECF8]">Đóng ✕</button>
        </div>
        {children}
      </div>
    </div>
  )
}

function FormButtons({ onCancel, label }: { onCancel: () => void; label: string }) {
  return (
    <div className="mt-7 flex flex-col-reverse justify-end gap-3 sm:flex-row">
      <button type="button" onClick={onCancel} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#526987] transition hover:bg-[#F7F9FE]">Hủy</button>
      <button type="submit" className="rounded-xl bg-[#2465DE] px-6 py-3 font-extrabold text-white transition hover:bg-blue-700">{label}</button>
    </div>
  )
}

/* ---------- Form chủ đề và bài học ---------- */

function TopicForm({ initial, seriesNames, onSave, onCancel }: {
  initial: Topic | null; seriesNames: string[]; onSave: (title: string, seriesName: string) => void; onCancel: () => void
}) {
  const [title, setTitle] = useState(initial?.title ?? '')
  const [seriesName, setSeriesName] = useState(initial?.seriesName ?? seriesNames[0] ?? '')

  return (
    <Modal eyebrow={initial ? 'CẬP NHẬT' : 'TẠO MỚI'} title={initial ? 'Sửa chủ đề' : 'Thêm chủ đề'} onClose={onCancel}>
      <form onSubmit={(event: FormEvent) => { event.preventDefault(); if (title.trim()) onSave(title.trim(), seriesName) }} className="grid gap-4">
        <label className="grid gap-2 text-sm font-bold text-[#526987]">
          Tên chủ đề
          <input required autoFocus value={title} maxLength={120} onChange={(event) => setTitle(event.target.value)} placeholder="Ví dụ: Máy tính và em" className={input} />
        </label>
        {seriesNames.length > 0 && (
          <label className="grid gap-2 text-sm font-bold text-[#526987]">
            Bộ sách
            <select value={seriesName} onChange={(event) => setSeriesName(event.target.value)} className={input}>
              {seriesNames.map((name) => <option key={name}>{name}</option>)}
            </select>
          </label>
        )}
        <FormButtons onCancel={onCancel} label="Lưu chủ đề" />
      </form>
    </Modal>
  )
}

function LessonForm({ topicTitle, initial, onSave, onCancel }: {
  topicTitle: string; initial: Lesson | null; onSave: (lesson: Omit<Lesson, 'key' | 'backendId'>) => void; onCancel: () => void
}) {
  const [num, setNum] = useState(initial?.number != null ? String(initial.number) : '')
  const [title, setTitle] = useState(initial?.title ?? '')
  const [content, setContent] = useState(initial?.content ?? '')

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!title.trim()) return
    onSave({ number: num ? Number(num) : null, title: title.trim(), content: content.trim() })
  }

  // Esc hoặc bấm ra ngoài khi đang soạn dở thì hỏi lại, tránh mất nội dung.
  const dirty = content !== (initial?.content ?? '') || title !== (initial?.title ?? '')
  const cancel = () => { if (!dirty || window.confirm('Bỏ các thay đổi chưa lưu?')) onCancel() }

  return (
    <Modal eyebrow={topicTitle} title={initial ? 'Sửa bài học' : 'Thêm bài học'} onClose={cancel} size="max-w-6xl">
      <form onSubmit={submit} className="grid gap-4 sm:grid-cols-[110px_1fr]">
        <label className="grid gap-2 text-sm font-bold text-[#526987]">
          Số bài
          <input type="number" min={1} max={999} value={num} onChange={(event) => setNum(event.target.value)} placeholder="1" className={input} />
        </label>
        <label className="grid gap-2 text-sm font-bold text-[#526987]">
          Tên bài học
          <input required autoFocus value={title} maxLength={160} onChange={(event) => setTitle(event.target.value)} placeholder="Ví dụ: Các bộ phận của máy tính" className={input} />
        </label>
        <div className="grid gap-2 sm:col-span-2">
          <p className="text-sm font-bold text-[#526987]">Nội dung bài <span className="font-semibold text-[#91A2BA]">· dùng các nút để định dạng, khung bên phải là bản học sinh sẽ thấy</span></p>
          <LessonContentEditor value={content} onChange={setContent} />
        </div>
        <div className="sm:col-span-2"><FormButtons onCancel={cancel} label="Lưu bài học" /></div>
      </form>
    </Modal>
  )
}

/* ---------- Xem nội dung bài ---------- */

function LessonView({ lesson, onEdit, onClose }: { lesson: Lesson; onEdit: () => void; onClose: () => void }) {
  const [state, setState] = useState<{ units: KnowledgeUnit[]; error: string } | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (!lesson.backendId) return
    const controller = new AbortController()
    api.knowledgeUnits(lesson.backendId, controller.signal)
      .then((units) => { if (!controller.signal.aborted) setState({ units, error: '' }) })
      .catch((cause) => { if (!controller.signal.aborted) setState({ units: [], error: errorMessage(cause) }) })
    return () => controller.abort()
  }, [lesson.backendId, attempt])

  return (
    <Modal eyebrow="NỘI DUNG BÀI" title={lessonName(lesson)} onClose={onClose} size="max-w-3xl">
      <div className="grid max-h-[65vh] gap-4 overflow-y-auto pr-1">
        {lesson.content && (
          <section className="rounded-2xl border border-[#E0EAF8] p-5 sm:p-6">
            <LessonContent content={lesson.content} />
          </section>
        )}

        {lesson.backendId && <h3 className="mt-2 text-base font-black text-[#193456]">🎯 Mục tiêu kiến thức <span className="text-sm font-semibold text-[#91A2BA]">(từ hệ thống)</span></h3>}
        {lesson.backendId && (
          !state ? <div className="h-24 animate-pulse rounded-2xl bg-[#F1F5FC]" />
            : state.error ? (
              <p role="alert" className="rounded-2xl bg-red-50 p-4 font-semibold text-red-600">
                {state.error} <button type="button" onClick={() => { setState(null); setAttempt((value) => value + 1) }} className="ml-1 font-extrabold underline">Thử lại</button>
              </p>
            ) : state.units.length === 0 ? (
              <p className="rounded-2xl bg-[#F7F9FE] p-4 font-semibold text-[#5A7192]">Bài này chưa có đơn vị kiến thức trong hệ thống.</p>
            ) : state.units.map((unit) => (
              <section key={unit.id} className="rounded-2xl border border-[#E0EAF8] p-4">
                <p className="text-base font-black text-[#193456]">{unit.title}</p>
                <p className="mt-1 text-base text-[#526987]">{unit.learning_objective}</p>
                {unit.notes && <>
                  <p className="mt-2 text-sm font-bold text-emerald-700">📝 Ghi chú</p>
                  <p className="text-base text-[#526987]">{unit.notes}</p>
                </>}
              </section>
            ))
        )}

        {!lesson.backendId && !lesson.content && (
          <p className="rounded-2xl bg-[#F7F9FE] p-4 font-semibold text-[#5A7192]">Bài này chưa có nội dung. Bấm "Sửa" để thêm.</p>
        )}
      </div>
      <div className="mt-6 flex justify-end">
        <button type="button" onClick={onEdit} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#2465DE] transition hover:bg-[#F4F8FF]">Sửa bài học</button>
      </div>
    </Modal>
  )
}

/* ---------- Bước 2 + 3: chủ đề của một lớp, bài học của một chủ đề ---------- */

type Dialog =
  | { kind: 'topic'; topic: Topic | null }
  | { kind: 'lesson'; topic: Topic; lesson: Lesson | null }
  | { kind: 'view'; topic: Topic; lesson: Lesson }
  | null

const searchBox = 'w-full rounded-2xl border border-[#D8E5F7] bg-[#F9FBFF] px-4 py-3 text-[#193456] outline-none transition placeholder:text-[#91A2BA] focus:border-[#2465DE] focus:ring-2 focus:ring-blue-100 sm:w-72'
const primaryBtn = 'shrink-0 rounded-2xl bg-[#2465DE] px-5 py-3 font-extrabold text-white shadow-sm transition hover:bg-blue-700'
const backBtn = 'shrink-0 rounded-2xl border border-[#D8E5F7] bg-white px-5 py-3 font-extrabold text-[#2465DE] transition hover:bg-[#F4F8FF]'
const note = '💡 Danh sách và nội dung bài lấy từ hệ thống. Thêm, sửa, xóa hiện chỉ áp dụng trên trang này (chưa lưu vào cơ sở dữ liệu).'

function PageHeader({ icon, iconBg, title, subtitle, back, onBack }: {
  icon: string; iconBg: string; title: string; subtitle: string; back: string; onBack: () => void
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
      <button type="button" onClick={onBack} className={backBtn}>{back}</button>
    </header>
  )
}

/**
 * Giữ state chủ đề/bài học cho cả lớp, để chuyển qua lại giữa danh sách chủ đề
 * và trang bài học không làm mất các thay đổi. Chỉ dựng sau khi tải xong.
 */
function GradeBoard({ grade, initial, seriesNames, topicKey, openTopic, onBackToGrades }: {
  grade: number
  initial: LessonCatalogItem[]
  seriesNames: string[]
  topicKey: string | null
  openTopic: (key: string | null) => void
  onBackToGrades: () => void
}) {
  const option = GRADE_OPTIONS.find((item) => item.id === grade)
  const [topics, setTopics] = useState<Topic[]>(() => toTopics(initial))
  const [series, setSeries] = useState('all')
  const [search, setSearch] = useState('')
  const [dialog, setDialog] = useState<Dialog>(null)
  const close = () => setDialog(null)

  const updateTopic = (key: string, change: (topic: Topic) => Topic) =>
    setTopics((list) => list.map((topic) => (topic.key === key ? change(topic) : topic)))

  function saveTopic(title: string, seriesName: string) {
    if (dialog?.kind !== 'topic') return
    if (dialog.topic) updateTopic(dialog.topic.key, (topic) => ({ ...topic, title, seriesName }))
    else setTopics((list) => [...list, { key: newKey(), title, seriesName, lessons: [] }])
    close()
  }

  function deleteTopic(topic: Topic) {
    const warning = topic.lessons.length ? `\nCác ${topic.lessons.length} bài học trong chủ đề cũng sẽ bị xóa.` : ''
    if (window.confirm(`Xóa chủ đề "${topic.title}"?${warning}`)) {
      setTopics((list) => list.filter((item) => item.key !== topic.key))
      if (topicKey === topic.key) openTopic(null)
    }
  }

  function saveLesson(values: Omit<Lesson, 'key' | 'backendId'>) {
    if (dialog?.kind !== 'lesson') return
    const { topic, lesson } = dialog
    updateTopic(topic.key, (current) => {
      const lessons = lesson
        ? current.lessons.map((item) => (item.key === lesson.key ? { ...item, ...values } : item))
        : [...current.lessons, { key: newKey(), backendId: null, ...values }]
      return { ...current, lessons: lessons.sort((a, b) => (a.number ?? 999) - (b.number ?? 999)) }
    })
    close()
  }

  function deleteLesson(topic: Topic, lesson: Lesson) {
    if (window.confirm(`Xóa bài "${lessonName(lesson)}"?`)) {
      updateTopic(topic.key, (current) => ({ ...current, lessons: current.lessons.filter((item) => item.key !== lesson.key) }))
    }
  }

  const keyword = search.trim().toLocaleLowerCase('vi')
  const matches = (text: string) => text.toLocaleLowerCase('vi').includes(keyword)
  const topicIndex = topics.findIndex((topic) => topic.key === topicKey)
  const current = topicIndex >= 0 ? topics[topicIndex] : null

  const dialogs = <>
    {dialog?.kind === 'topic' && <TopicForm initial={dialog.topic} seriesNames={seriesNames} onSave={saveTopic} onCancel={close} />}
    {dialog?.kind === 'lesson' && <LessonForm topicTitle={dialog.topic.title} initial={dialog.lesson} onSave={saveLesson} onCancel={close} />}
    {dialog?.kind === 'view' && (
      <LessonView lesson={dialog.lesson} onClose={close} onEdit={() => setDialog({ kind: 'lesson', topic: dialog.topic, lesson: dialog.lesson })} />
    )}
  </>

  /* ----- Bước 3: bài học của một chủ đề ----- */
  if (current) {
    const theme = TOPIC_THEMES[topicIndex % TOPIC_THEMES.length]
    const lessons = current.lessons.filter((lesson) => !keyword || matches(lesson.title))
    return (
      <>
        <PageHeader
          icon={theme.icon} iconBg={theme.theme} title={current.title}
          subtitle={[`Lớp ${grade}`, current.seriesName, `${current.lessons.length} bài học`].filter(Boolean).join(' · ')}
          back="← Danh sách chủ đề" onBack={() => { setSearch(''); openTopic(null) }}
        />

        <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
          <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-xl font-black text-[#193456] sm:text-2xl">Danh sách bài học</h2>
              <p className="mt-1 text-sm font-semibold text-[#5A7192]">Bấm "Xem" để đọc nội dung bài.</p>
            </div>
            <div className="flex flex-col gap-3 sm:flex-row">
              <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Tìm bài học..." aria-label="Tìm bài học" className={searchBox} />
              <button type="button" onClick={() => setDialog({ kind: 'lesson', topic: current, lesson: null })} className={primaryBtn}>+ Thêm bài học</button>
            </div>
          </div>

          {lessons.length === 0 ? (
            <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192]">
              {current.lessons.length ? 'Không tìm thấy bài học.' : 'Chủ đề này chưa có bài học. Bấm "+ Thêm bài học" để bắt đầu.'}
            </div>
          ) : (
            <ul className="grid gap-3">
              {lessons.map((lesson) => (
                <li key={lesson.key} className="flex flex-wrap items-center gap-4 rounded-2xl border border-[#E0EAF8] p-4 transition hover:shadow-md sm:p-5">
                  <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-[#EAF2FF] text-lg font-black text-[#2465DE]">{lesson.number ?? '•'}</span>
                  <div className="min-w-0 flex-1">
                    <p className="text-lg font-black text-[#193456]">
                      {lesson.title}
                      {!lesson.backendId && <span className="ml-2 rounded-full bg-amber-50 px-2 py-0.5 align-middle text-xs font-extrabold text-amber-700">Mới</span>}
                    </p>
                    {lesson.content && <p className="mt-0.5 line-clamp-1 text-sm text-[#5A7192]">{plainText(lesson.content)}</p>}
                  </div>
                  <div className="flex shrink-0 gap-2">
                    <button type="button" onClick={() => setDialog({ kind: 'view', topic: current, lesson })} className="rounded-xl bg-[#2465DE] px-4 py-2 text-sm font-bold text-white transition hover:bg-blue-700">Xem</button>
                    <button type="button" onClick={() => setDialog({ kind: 'lesson', topic: current, lesson })} className="rounded-xl border border-[#D8E5F7] px-4 py-2 text-sm font-bold text-[#2465DE] transition hover:bg-[#F4F8FF]">Sửa</button>
                    <button type="button" onClick={() => deleteLesson(current, lesson)} className="rounded-xl border border-red-200 px-4 py-2 text-sm font-bold text-red-600 transition hover:bg-red-50">Xóa</button>
                  </div>
                </li>
              ))}
            </ul>
          )}
          <p className="mt-5 text-sm font-semibold text-[#91A2BA]">{note}</p>
        </section>
        {dialogs}
      </>
    )
  }

  /* ----- Bước 2: danh sách chủ đề của lớp ----- */
  const visible = topics.filter((topic) => (series === 'all' || topic.seriesName === series) && (!keyword || matches(topic.title)))

  return (
    <>
      <PageHeader
        icon={option?.icon ?? '📘'} iconBg={option?.color ?? 'bg-[#EAF2FF]'} title={`Chủ đề Lớp ${grade}`}
        subtitle={`${topics.length} chủ đề · ${topics.reduce((sum, topic) => sum + topic.lessons.length, 0)} bài học`}
        back="← Danh sách lớp" onBack={onBackToGrades}
      />

      <section className="rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7">
        <div className="mb-6 flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap gap-2" role="group" aria-label="Lọc theo bộ sách">
            {['all', ...seriesNames].map((name) => (
              <button
                key={name} type="button" onClick={() => setSeries(name)} aria-pressed={series === name}
                className={`rounded-full px-4 py-2 text-sm font-bold transition ${series === name ? 'bg-[#2465DE] text-white' : 'bg-[#F1F5FC] text-[#526987] hover:bg-[#E4ECF8]'}`}
              >
                {name === 'all' ? 'Tất cả bộ sách' : name}
              </button>
            ))}
          </div>
          <div className="flex flex-col gap-3 sm:flex-row">
            <input type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Tìm chủ đề..." aria-label="Tìm chủ đề" className={searchBox} />
            <button type="button" onClick={() => setDialog({ kind: 'topic', topic: null })} className={primaryBtn}>+ Thêm chủ đề</button>
          </div>
        </div>

        {visible.length === 0 ? (
          <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192]">
            {topics.length ? 'Không tìm thấy chủ đề.' : `Lớp ${grade} chưa có chủ đề. Bấm "+ Thêm chủ đề" để bắt đầu.`}
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {visible.map((topic) => {
              const theme = TOPIC_THEMES[topics.indexOf(topic) % TOPIC_THEMES.length]
              return (
                <article key={topic.key} className="flex flex-col rounded-3xl border border-[#E0EAF8] p-5 transition hover:-translate-y-0.5 hover:shadow-md sm:p-6">
                  <div className={`flex h-16 w-16 items-center justify-center rounded-2xl text-3xl ${theme.theme}`}>{theme.icon}</div>
                  <h3 className="mt-4 flex-1 text-lg font-black leading-7 text-[#193456] sm:text-xl">{topic.title}</h3>
                  <div className="mt-3 flex flex-wrap gap-2 text-sm font-bold text-[#526987]">
                    {topic.seriesName && <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">{topic.seriesName}</span>}
                    <span className="rounded-lg bg-[#F1F5FC] px-3 py-2">{topic.lessons.length} bài học</span>
                  </div>
                  <div className="mt-5 flex gap-2 border-t border-[#E8EFF9] pt-4">
                    <button type="button" onClick={() => { setSearch(''); openTopic(topic.key) }} className="flex-1 rounded-xl bg-[#2465DE] px-3 py-3 text-sm font-extrabold text-white transition hover:bg-blue-700 sm:text-base">
                      Xem bài học →
                    </button>
                    <button type="button" onClick={() => setDialog({ kind: 'topic', topic })} className="rounded-xl border border-[#D8E5F7] px-3 py-3 text-sm font-bold text-[#2465DE] transition hover:bg-[#F4F8FF] sm:text-base">Sửa</button>
                    <button type="button" onClick={() => deleteTopic(topic)} className="rounded-xl border border-red-200 px-3 py-3 text-sm font-bold text-red-600 transition hover:bg-red-50 sm:text-base">Xóa</button>
                  </div>
                </article>
              )
            })}
          </div>
        )}
        <p className="mt-5 text-sm font-semibold text-[#91A2BA]">{note}</p>
      </section>
      {dialogs}
    </>
  )
}

/** Tải danh mục bài của lớp rồi mới dựng GradeBoard (state khởi tạo từ dữ liệu thật). */
function GradeTopics({ grade, topicKey, openTopic, onBack }: {
  grade: number; topicKey: string | null; openTopic: (key: string | null) => void; onBack: () => void
}) {
  const { lessons, seriesList, loading, error, retry } = useGradeLessons(grade)

  if (loading) return <div className="grid gap-4">{[0, 1, 2].map((i) => <div key={i} className="h-28 animate-pulse rounded-3xl bg-white" />)}</div>
  if (error) return (
    <div role="alert" className="rounded-3xl bg-red-50 p-8 text-center font-semibold text-red-600">
      {error} <button type="button" onClick={retry} className="ml-2 font-extrabold underline">Thử lại</button>
    </div>
  )
  return (
    <GradeBoard
      grade={grade} initial={lessons} seriesNames={seriesList.map((item) => item.name)}
      topicKey={topicKey} openTopic={openTopic} onBackToGrades={onBack}
    />
  )
}

export default function LessonManager() {
  const [params, setParams] = useSearchParams()
  const gradeParam = params.get('grade')
  const grade = isSupportedGrade(gradeParam) ? Number(gradeParam) : null
  const topicKey = params.get('topic')

  return (
    <div className="min-h-screen w-full bg-[#F3F7FE] px-4 pb-10 pt-7 sm:px-7 lg:px-10 xl:px-12">
      {grade ? (
        <GradeTopics
          key={grade} grade={grade} topicKey={topicKey} onBack={() => setParams({})}
          openTopic={(key) => setParams(key ? { grade: String(grade), topic: key } : { grade: String(grade) })}
        />
      ) : (
        <>
          <header className="mb-7">
            <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">Quản lý chủ đề</h1>
            <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-lg">Chọn một lớp để quản lý chủ đề và bài học của lớp đó.</p>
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
