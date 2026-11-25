import { useState, type InputHTMLAttributes } from 'react'

type Props = Omit<InputHTMLAttributes<HTMLInputElement>, 'type'>

/** Ô mật khẩu có nút con mắt ở cuối khung để hiện/ẩn mật khẩu. */
export default function PasswordInput({ className = '', ...props }: Props) {
  const [visible, setVisible] = useState(false)
  const label = visible ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'

  return (
    <span className="relative block">
      <input
        {...props}
        type={visible ? 'text' : 'password'}
        className={`w-full rounded-xl border border-[#D8E5F7] py-3 pl-4 pr-12 outline-none focus:border-[#2465DE] focus:ring-2 focus:ring-[#2465DE]/20 ${className}`}
      />
      <button
        type="button"
        onClick={() => setVisible((value) => !value)}
        aria-label={label}
        aria-pressed={visible}
        title={label}
        className="absolute inset-y-0 right-0 flex w-12 items-center justify-center rounded-r-xl text-[#5A7192] transition hover:text-[#2465DE] focus:outline-none focus-visible:text-[#2465DE] focus-visible:ring-2 focus-visible:ring-[#2465DE]/40"
      >
        <svg viewBox="0 0 24 24" fill="none" className="h-5 w-5" aria-hidden="true">
          <path d="M2.5 12S6 5 12 5s9.5 7 9.5 7-3.5 7-9.5 7-9.5-7-9.5-7Z" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
          <circle cx="12" cy="12" r="3" stroke="currentColor" strokeWidth="1.8" />
          {visible && <path d="m4 4 16 16" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />}
        </svg>
      </button>
    </span>
  )
}
