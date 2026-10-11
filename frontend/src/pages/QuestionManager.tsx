import { useMemo, useState, type ReactNode } from 'react'

type QuestionType = 'Trắc nghiệm' | 'Kéo thả' | 'Chọn vùng trên hình'

type Question = {
  id: number
  lesson: string
  type: QuestionType
  title: string
  options: string[]
  answer: string
  explanation: string
  hints: string[]
}

const initialQuestions: Question[] = [
  {
    id: 1,
    lesson: 'Các bộ phận của máy tính',
    type: 'Trắc nghiệm',
    title: 'Bộ phận nào dùng để nhập chữ vào máy tính?',
    options: ['Màn hình', 'Bàn phím', 'Loa', 'Máy in'],
    answer: 'Bàn phím',
    explanation: 'Bàn phím giúp em nhập chữ, số và lệnh vào máy tính.',
    hints: ['Quan sát các bộ phận trên bàn học.', 'Bộ phận này có nhiều phím.', 'Đáp án là bàn phím.'],
  },
  {
    id: 2,
    lesson: 'Các bộ phận của máy tính',
    type: 'Kéo thả',
    title: 'Sắp xếp các bước bật máy tính theo đúng thứ tự.',
    options: ['Bật màn hình', 'Bật nguồn máy tính', 'Chờ máy khởi động'],
    answer: 'Bật nguồn máy tính → Bật màn hình → Chờ máy khởi động',
    explanation: 'Thực hiện đúng thứ tự và làm theo hướng dẫn của giáo viên.',
    hints: ['Bắt đầu với nút nguồn.', 'Sau đó bật màn hình.', 'Cuối cùng chờ máy khởi động.'],
  },
]

const blankQuestion = (): Omit<Question, 'id'> => ({
  lesson: 'Các bộ phận của máy tính',
  type: 'Trắc nghiệm',
  title: '',
  options: ['', '', '', ''],
  answer: '',
  explanation: '',
  hints: ['', '', ''],
})

function Panel({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <section className={`rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-7 ${className}`}>{children}</section>
}

function QuestionManager() {
  const [questions, setQuestions] = useState<Question[]>(initialQuestions)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [form, setForm] = useState<Omit<Question, 'id'> | Question>(blankQuestion())
  const [search, setSearch] = useState('')
  const [filterType, setFilterType] = useState<'Tất cả' | QuestionType>('Tất cả')
  const [showForm, setShowForm] = useState(false)

  const filtered = useMemo(() => questions.filter((q) => {
    const matchesSearch = `${q.title} ${q.lesson}`.toLowerCase().includes(search.toLowerCase())
    return matchesSearch && (filterType === 'Tất cả' || q.type === filterType)
  }), [questions, search, filterType])

  const updateField = <K extends keyof Omit<Question, 'id'>>(key: K, value: Omit<Question, 'id'>[K]) => {
    setForm((current) => ({ ...current, [key]: value }))
  }

  const startNew = () => {
    setEditingId(null)
    setForm(blankQuestion())
    setShowForm(true)
  }

  const startEdit = (question: Question) => {
    setEditingId(question.id)
    setForm({ ...question, options: [...question.options], hints: [...question.hints] })
    setShowForm(true)
  }

  const saveQuestion = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const normalized: Omit<Question, 'id'> = {
      lesson: form.lesson.trim() || 'Các bộ phận của máy tính',
      type: form.type,
      title: form.title.trim(),
      options: form.options.map((option) => option.trim()).filter(Boolean),
      answer: form.answer.trim(),
      explanation: form.explanation.trim(),
      hints: form.hints.map((hint) => hint.trim()).filter(Boolean),
    }
    if (!normalized.title || !normalized.answer) {
      window.alert('Vui lòng nhập nội dung câu hỏi và đáp án.')
      return
    }
    if (editingId !== null) {
      setQuestions((items) => items.map((item) => item.id === editingId ? { ...normalized, id: editingId } : item))
    } else {
      setQuestions((items) => [{ ...normalized, id: Math.max(0, ...items.map((item) => item.id)) + 1 }, ...items])
    }
    setShowForm(false)
  }

  const deleteQuestion = (id: number) => {
    if (window.confirm('Bạn có chắc muốn xóa câu hỏi này?')) {
      setQuestions((items) => items.filter((item) => item.id !== id))
    }
  }

  return (
    <div className="min-h-screen w-full bg-[#F3F7FE] px-4 py-5 sm:px-7 lg:px-10 xl:px-12">
      <header className="mb-7 flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="mb-2 text-sm font-extrabold uppercase tracking-[0.16em] text-[#2465DE]">KHU VỰC GIÁO VIÊN</p>
          <h1 className="text-3xl font-black text-[#193456] sm:text-4xl">Quản lý câu hỏi</h1>
          <p className="mt-2 text-base font-semibold text-[#5A7192] sm:text-lg">Tạo câu hỏi, đáp án và gợi ý cho Tí Bot.</p>
        </div>
        <button onClick={startNew} className="rounded-2xl bg-[#2465DE] px-6 py-4 font-extrabold text-white shadow-sm transition hover:bg-blue-700">
          + Tạo câu hỏi mới
        </button>
      </header>

      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[
          { label: 'Tổng số câu hỏi', value: questions.length, icon: '📝' },
          { label: 'Trắc nghiệm', value: questions.filter((q) => q.type === 'Trắc nghiệm').length, icon: '☑️' },
          { label: 'Dạng tương tác khác', value: questions.filter((q) => q.type !== 'Trắc nghiệm').length, icon: '🧩' },
        ].map((stat) => (
          <Panel key={stat.label} className="flex items-center gap-4">
            <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-[#EAF2FF] text-2xl">{stat.icon}</div>
            <div><p className="text-sm font-bold text-[#5A7192]">{stat.label}</p><p className="mt-1 text-3xl font-black text-[#193456]">{stat.value}</p></div>
          </Panel>
        ))}
      </div>

      <Panel>
        <div className="mb-5 flex flex-col gap-3 lg:flex-row">
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Tìm theo nội dung câu hỏi hoặc bài học..." className="min-w-0 flex-1 rounded-2xl border border-[#D8E5F7] bg-[#F9FBFF] px-4 py-3.5 outline-none focus:border-[#2465DE]" />
          <select value={filterType} onChange={(e) => setFilterType(e.target.value as typeof filterType)} className="rounded-2xl border border-[#D8E5F7] bg-white px-4 py-3.5 font-bold text-[#193456]">
            <option>Tất cả</option><option>Trắc nghiệm</option><option>Kéo thả</option><option>Chọn vùng trên hình</option>
          </select>
        </div>

        <div className="space-y-4">
          {filtered.map((question, index) => (
            <article key={question.id} className="rounded-2xl border border-[#E0EAF8] p-4 sm:p-5">
              <div className="flex flex-col gap-4 xl:flex-row xl:items-start xl:justify-between">
                <div className="flex min-w-0 gap-4">
                  <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[#EAF2FF] font-black text-[#2465DE]">{index + 1}</div>
                  <div className="min-w-0">
                    <div className="mb-2 flex flex-wrap gap-2">
                      <span className="rounded-full bg-[#EAF2FF] px-3 py-1 text-xs font-extrabold text-[#2465DE]">{question.type}</span>
                      <span className="rounded-full bg-[#F1F5FC] px-3 py-1 text-xs font-bold text-[#5A7192]">{question.lesson}</span>
                    </div>
                    <h2 className="text-lg font-extrabold text-[#193456] sm:text-xl">{question.title}</h2>
                    {question.options.length > 0 && <ul className="mt-3 grid gap-2 sm:grid-cols-2">{question.options.map((option, i) => <li key={`${option}-${i}`} className="rounded-xl bg-[#F7F9FE] px-3 py-2 text-sm font-semibold text-[#526987]">{String.fromCharCode(65 + i)}. {option}</li>)}</ul>}
                    <p className="mt-3 text-sm font-bold text-emerald-700">Đáp án: {question.answer}</p>
                    {question.explanation && <p className="mt-1 text-sm text-[#5A7192]">{question.explanation}</p>}
                  </div>
                </div>
                <div className="flex shrink-0 gap-2 xl:pl-4">
                  <button onClick={() => startEdit(question)} className="rounded-xl border border-[#D8E5F7] px-4 py-2.5 font-bold text-[#2465DE] hover:bg-[#F4F8FF]">Sửa</button>
                  <button onClick={() => deleteQuestion(question.id)} className="rounded-xl border border-red-200 px-4 py-2.5 font-bold text-red-600 hover:bg-red-50">Xóa</button>
                </div>
              </div>
            </article>
          ))}
          {filtered.length === 0 && <div className="rounded-2xl bg-[#F7F9FE] p-10 text-center font-semibold text-[#5A7192]">Không tìm thấy câu hỏi phù hợp.</div>}
        </div>
      </Panel>

      {showForm && (
        <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-[#102744]/50 p-3 py-6 sm:p-8">
          <form onSubmit={saveQuestion} className="my-auto w-full max-w-4xl rounded-3xl bg-white p-5 shadow-2xl sm:p-8">
            <div className="mb-6 flex items-start justify-between gap-4">
              <div><p className="text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">{editingId ? 'CẬP NHẬT' : 'TẠO MỚI'}</p><h2 className="mt-1 text-2xl font-black text-[#193456] sm:text-3xl">{editingId ? 'Sửa câu hỏi' : 'Tạo câu hỏi'}</h2></div>
              <button type="button" onClick={() => setShowForm(false)} className="rounded-xl bg-[#F1F5FC] px-3 py-2 font-bold text-[#5A7192]">Đóng ✕</button>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="grid gap-2 text-sm font-bold text-[#526987] sm:col-span-2">Tên bài học<input value={form.lesson} onChange={(e) => updateField('lesson', e.target.value)} className="rounded-xl border border-[#D8E5F7] px-4 py-3 text-base font-medium text-[#193456]" /></label>
              <label className="grid gap-2 text-sm font-bold text-[#526987]">Dạng câu hỏi<select value={form.type} onChange={(e) => updateField('type', e.target.value as QuestionType)} className="rounded-xl border border-[#D8E5F7] bg-white px-4 py-3 text-base text-[#193456]"><option>Trắc nghiệm</option><option>Kéo thả</option><option>Chọn vùng trên hình</option></select></label>
              <label className="grid gap-2 text-sm font-bold text-[#526987] sm:col-span-2">Nội dung câu hỏi<textarea required rows={2} value={form.title} onChange={(e) => updateField('title', e.target.value)} className="rounded-xl border border-[#D8E5F7] px-4 py-3 text-base font-medium text-[#193456]" placeholder="Nhập nội dung câu hỏi..." /></label>
              <div className="grid gap-3 sm:col-span-2 sm:grid-cols-2">
                {form.options.map((option, i) => <label key={i} className="grid gap-2 text-sm font-bold text-[#526987]">Lựa chọn {i + 1}<input value={option} onChange={(e) => updateField('options', form.options.map((old, j) => i === j ? e.target.value : old))} className="rounded-xl border border-[#D8E5F7] px-4 py-3 text-base font-medium text-[#193456]" placeholder={`Đáp án lựa chọn ${i + 1}`} /></label>)}
              </div>
              <label className="grid gap-2 text-sm font-bold text-[#526987] sm:col-span-2">Đáp án đúng<input required value={form.answer} onChange={(e) => updateField('answer', e.target.value)} className="rounded-xl border border-[#D8E5F7] px-4 py-3 text-base font-medium text-[#193456]" placeholder="Nhập đáp án đúng" /></label>
              <label className="grid gap-2 text-sm font-bold text-[#526987] sm:col-span-2">Giải thích đáp án<textarea rows={2} value={form.explanation} onChange={(e) => updateField('explanation', e.target.value)} className="rounded-xl border border-[#D8E5F7] px-4 py-3 text-base font-medium text-[#193456]" /></label>
              {form.hints.map((hint, i) => <label key={i} className="grid gap-2 text-sm font-bold text-[#526987]">Gợi ý Tí Bot {i + 1}<input value={hint} onChange={(e) => updateField('hints', form.hints.map((old, j) => i === j ? e.target.value : old))} className="rounded-xl border border-[#D8E5F7] px-4 py-3 text-base font-medium text-[#193456]" /></label>)}
            </div>
            {form.type === 'Chọn vùng trên hình' && <p className="mt-4 rounded-xl bg-amber-50 p-3 text-sm font-semibold text-amber-800">Lưu ý: phiên bản này mới lưu nội dung và đáp án dạng chữ; chưa có công cụ tải ảnh và đánh dấu vùng tương tác.</p>}
            <div className="mt-7 flex flex-col-reverse justify-end gap-3 sm:flex-row"><button type="button" onClick={() => setShowForm(false)} className="rounded-xl border border-[#D8E5F7] px-5 py-3 font-bold text-[#526987]">Hủy</button><button type="submit" className="rounded-xl bg-[#2465DE] px-6 py-3 font-extrabold text-white hover:bg-blue-700">Lưu câu hỏi</button></div>
          </form>
        </div>
      )}
    </div>
  )
}

export default QuestionManager