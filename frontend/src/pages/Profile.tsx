import { useState, type FormEvent } from 'react'
import ChangePasswordForm from '../components/ChangePasswordForm'
import { useAuth } from '../auth/useAuth'
import { MAX_NAME_LENGTH } from '../lib/displayName'
import { GRADE_OPTIONS } from '../lib/grades'
import { useSavedGrade } from '../lib/useSavedGrade'
import { chooseGrade as saveGradeSynced } from '../lib/profileSync'
import { useProgressDashboard } from '../lib/progress'

const card = 'rounded-[26px] border border-[#D8E5F7] bg-white p-5 shadow-[0_5px_18px_rgba(30,65,115,0.05)] sm:p-6'
const dateFormat = new Intl.DateTimeFormat('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' })

export default function Profile() {

  const { student, accountName, setDisplayName } = useAuth()
  const grade = useSavedGrade(student?.id)
  const [editingName, setEditingName] = useState(false)
  const [draftName, setDraftName] = useState('')
  const [nameError, setNameError] = useState('')
  const [nameNote, setNameNote] = useState('')
  const { summary } = useProgressDashboard(Number(grade || 3))
  const customName = !!student && student.name !== accountName

  function startEditName() {
    setDraftName(student?.name ?? '')
    setNameError('')
    setEditingName(true)
  }

  async function saveName(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const value = draftName.trim().replace(/\s+/g, ' ')
    if (!value) { setNameError('Em nhập tên nhé.'); return }
    if (value.length > MAX_NAME_LENGTH) { setNameError(`Tên tối đa ${MAX_NAME_LENGTH} ký tự.`); return }
    setEditingName(false)
    if (value === student?.name) return
    const where = await setDisplayName(value === accountName ? '' : value)
    setNameNote(where === 'server' ? 'Đã lưu tên mới.' : 'Đã lưu tên trên máy này (chưa lưu được lên máy chủ).')
  }

  function chooseGrade(value: string) {
    saveGradeSynced(student?.id, accountName, value)
  }

  return (
    <main className="mx-auto w-full max-w-[1100px] space-y-6 px-5 pb-10 pt-7 sm:px-8">
      {/* Thẻ hồ sơ */}
      <section className="overflow-hidden rounded-[28px] border border-[#D8E5F7] bg-gradient-to-r from-[#CFE0FF] via-[#E3EDFF] to-[#FFF1D6] shadow-[0_5px_18px_rgba(30,65,115,0.05)]">
        <div className="px-5 py-6 sm:px-8 sm:py-8">
          <div className="flex flex-wrap items-center gap-5">
            <div className="flex h-24 w-24 shrink-0 items-center justify-center rounded-full border-4 border-white bg-[#FFF3D5] text-5xl leading-none shadow-sm sm:h-28 sm:w-28 sm:text-6xl" aria-hidden="true">
              👦🏻
            </div>
            <div className="min-w-0 flex-1">
              {editingName ? (
                <form onSubmit={saveName} className="flex flex-wrap items-center gap-2">
                  <input
                    autoFocus
                    value={draftName}
                    maxLength={MAX_NAME_LENGTH}
                    onChange={(event) => { setDraftName(event.target.value); setNameError('') }}
                    aria-label="Tên của em"
                    className="min-w-0 flex-1 rounded-xl border border-[#2465DE] px-4 py-2.5 text-xl font-black text-[#193456] outline-none ring-2 ring-[#2465DE]/20 sm:max-w-sm"
                  />
                  <button type="submit" className="rounded-xl bg-[#2465DE] px-4 py-2.5 font-extrabold text-white hover:bg-[#1954C5]">Lưu</button>
                  <button type="button" onClick={() => setEditingName(false)} className="rounded-xl border border-[#D8E5F7] px-4 py-2.5 font-extrabold text-[#5A7192] hover:bg-[#F3F7FE]">Hủy</button>
                </form>
              ) : (
                <div className="flex flex-wrap items-center gap-2">
                  <h1 className="break-words text-3xl font-black text-[#193456]">{student?.name}</h1>
                  <button
                    type="button"
                    onClick={startEditName}
                    aria-label="Sửa tên"
                    title="Sửa tên"
                    className="flex h-10 w-10 items-center justify-center rounded-full text-[#2465DE] transition hover:bg-[#EAF2FF]"
                  >
                    <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" aria-hidden="true">
                      <path d="m4 20 4.5-1 10-10a2.1 2.1 0 0 0-3-3l-10 10L4 20Z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
                    </svg>
                  </button>
                </div>
              )}
              {nameError && <p role="alert" className="mt-1 text-sm font-semibold text-red-600">{nameError}</p>}
              {nameNote && !editingName && <p role="status" className="mt-1 text-sm font-semibold text-[#5A7192]">{nameNote}</p>}
              <div className="mt-2 flex flex-wrap items-center gap-2 text-sm font-bold">
                <span className="rounded-full bg-white px-3 py-1 text-[#2465DE]">{student?.role === 'admin' ? 'Quản trị viên' : 'Học sinh'}</span>
                {grade && <span className="rounded-full bg-white px-3 py-1 text-[#9A6B00]">Lớp {grade}</span>}
                <span className="break-all text-[#5A7192]">{student?.email}</span>
              </div>
            </div>
          </div>
          {editingName && (
            <p className="mt-3 text-xs font-semibold text-[#8DA0BC]">
              Tên mới hiển thị trên thiết bị này. Để trống rồi lưu sẽ dùng lại tên trong tài khoản{accountName ? ` (“${accountName}”)` : ''}.
            </p>
          )}
        </div>
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        {/* Lớp học */}
        <section className={card}>
          <p className="text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">Lớp học của em</p>
          <p className="mt-1 font-semibold text-[#5A7192]">Chọn lớp để Tí Bot gợi ý đúng bài học.</p>
          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3" role="radiogroup" aria-label="Lớp học">
            {GRADE_OPTIONS.map((option) => {
              const active = grade === String(option.id)
              return (
                <button
                  key={option.id}
                  type="button"
                  role="radio"
                  aria-checked={active}
                  onClick={() => chooseGrade(String(option.id))}
                  className={`flex items-center gap-3 rounded-2xl border-2 p-4 text-left transition sm:flex-col sm:items-start ${
                    active ? 'border-[#2465DE] bg-[#F3F7FF]' : 'border-[#E7EEF8] bg-white hover:border-[#B9CFF3]'
                  }`}
                >
                  <span className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl text-2xl ${option.color}`} aria-hidden="true">{option.icon}</span>
                  <span>
                    <span className="flex items-center gap-1.5 text-lg font-black text-[#193456]">
                      {option.title}
                      {active && <span className="text-[#2465DE]" aria-hidden="true">✓</span>}
                    </span>
                    <span className="block text-sm font-semibold leading-5 text-[#5A7192]">{option.description}</span>
                  </span>
                </button>
              )
            })}
          </div>
        </section>

        {/* Tài khoản */}
        <section className={card}>
          <p className="text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">Tài khoản</p>
          <dl className="mt-4 space-y-3">
            <div className="flex items-center justify-between gap-3 rounded-2xl bg-[#F7FAFF] px-4 py-3">
              <dt className="text-sm font-bold text-[#5A7192]">Email</dt>
              <dd className="min-w-0 truncate font-bold text-[#193456]" title={student?.email}>{student?.email}</dd>
            </div>
            <div className="flex items-center justify-between gap-3 rounded-2xl bg-[#F7FAFF] px-4 py-3">
              <dt className="text-sm font-bold text-[#5A7192]">Tên tài khoản</dt>
              <dd className="min-w-0 truncate font-bold text-[#193456]">{accountName}{customName && <span className="ml-1 text-xs font-semibold text-[#8DA0BC]">(gốc)</span>}</dd>
            </div>
            <div className="flex items-center justify-between gap-3 rounded-2xl bg-[#F7FAFF] px-4 py-3">
              <dt className="text-sm font-bold text-[#5A7192]">Ngày tham gia</dt>
              <dd className="font-bold text-[#193456]">{student?.created_at ? dateFormat.format(new Date(student.created_at)) : '—'}</dd>
            </div>
          </dl>
          <ChangePasswordForm />
        </section>
      </div>

      {/* Thành tích (số liệu thật từ lịch sử học) */}
      <section className={card}>
        <p className="text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">Thành tích của em</p>
        <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
          {[
            { icon: '📚', value: summary ? `${summary.lessonsStudied}` : '…', unit: 'bài', label: 'Bài đã học', tone: 'bg-[#EAF2FF]' },
            { icon: '✏️', value: summary ? `${summary.questionsDone}` : '…', unit: 'câu', label: 'Câu đã luyện', tone: 'bg-[#FFF5DC]' },
            { icon: '🔥', value: summary ? `${summary.streak}` : '…', unit: 'ngày', label: 'Chuỗi ngày học', tone: 'bg-[#FFECE5]' },
          ].map((item) => (
            <article key={item.label} className={`flex items-center gap-4 rounded-3xl p-5 ${item.tone}`}>
              <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-white text-3xl shadow-[0_2px_6px_rgba(30,65,115,0.08)]" aria-hidden="true">{item.icon}</span>
              <div>
                <p className="text-[28px] font-black leading-none text-[#193456]">{item.value} <span className="text-base font-extrabold text-[#5A7192]">{item.unit}</span></p>
                <p className="mt-1.5 font-extrabold text-[#193456]">{item.label}</p>
              </div>
            </article>
          ))}
        </div>
      </section>
    </main>
  )
}
