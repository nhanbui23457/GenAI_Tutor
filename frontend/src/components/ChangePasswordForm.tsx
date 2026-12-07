import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'
import { api, errorMessage } from '../lib/api'
import { paths } from '../lib/routes'
import PasswordInput from './ui/PasswordInput'

/*
 * Đổi mật khẩu (POST /auth/change-password). Máy chủ thu hồi mọi phiên đăng nhập cũ
 * (token_version + 1), nên đổi xong phải đăng nhập lại bằng mật khẩu mới.
 */
export default function ChangePasswordForm() {
  const { logout } = useAuth()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [confirm, setConfirm] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (next.length < 8) return setError('Mật khẩu mới cần ít nhất 8 ký tự.')
    if (next !== confirm) return setError('Mật khẩu nhập lại chưa khớp.')
    if (next === current) return setError('Mật khẩu mới phải khác mật khẩu hiện tại.')
    setBusy(true)
    setError('')
    try {
      await api.changePassword(current, next)
      logout()
      navigate(paths.login, { replace: true, state: { passwordChanged: true } })
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setBusy(false)
    }
  }

  if (!open) {
    return (
      <button type="button" onClick={() => setOpen(true)} className="mt-4 rounded-xl border border-[#D8E5F7] px-4 py-2.5 text-sm font-extrabold text-[#2465DE] hover:bg-[#EAF2FF]">
        🔑 Đổi mật khẩu
      </button>
    )
  }

  return (
    <form onSubmit={submit} className="mt-4 grid gap-3 rounded-2xl bg-[#F7FAFF] p-4">
      <p className="font-extrabold text-[#193456]">🔑 Đổi mật khẩu</p>
      <label className="grid gap-1 text-sm font-bold text-[#526987]">
        Mật khẩu hiện tại
        <PasswordInput value={current} onChange={(e) => { setCurrent(e.target.value); setError('') }} autoComplete="current-password" required />
      </label>
      <label className="grid gap-1 text-sm font-bold text-[#526987]">
        Mật khẩu mới (ít nhất 8 ký tự)
        <PasswordInput value={next} onChange={(e) => { setNext(e.target.value); setError('') }} autoComplete="new-password" minLength={8} maxLength={128} required />
      </label>
      <label className="grid gap-1 text-sm font-bold text-[#526987]">
        Nhập lại mật khẩu mới
        <PasswordInput value={confirm} onChange={(e) => { setConfirm(e.target.value); setError('') }} autoComplete="new-password" required />
      </label>
      {error && <p role="alert" className="text-sm font-semibold text-red-600">{error}</p>}
      <p className="text-xs font-semibold text-[#8DA0BC]">Đổi xong em sẽ được đăng xuất để đăng nhập lại bằng mật khẩu mới.</p>
      <div className="flex gap-2">
        <button type="submit" disabled={busy} className="rounded-xl bg-[#2465DE] px-4 py-2.5 font-extrabold text-white hover:bg-[#1954C5] disabled:opacity-50">{busy ? 'Đang lưu…' : 'Lưu mật khẩu'}</button>
        <button type="button" onClick={() => { setOpen(false); setError(''); setCurrent(''); setNext(''); setConfirm('') }} className="rounded-xl border border-[#D8E5F7] px-4 py-2.5 font-bold text-[#5A7192] hover:bg-white">Hủy</button>
      </div>
    </form>
  )
}
