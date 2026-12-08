import { useEffect, useRef, useState } from 'react'
import LessonSections from '../LessonSections'

/*
 * Ô soạn nội dung bài học bằng Markdown: thanh công cụ chèn sẵn cú pháp
 * (giáo viên không cần biết Markdown) và khung xem trước đúng như học sinh thấy.
 * Ảnh hiện chèn bằng link; khi Backend có API tải ảnh lên Storage thì thay khung
 * "Chèn ảnh" bằng ô chọn file.
 */

type Props = {
  value: string
  onChange: (value: string) => void
  compact?: boolean
  fillHeight?: boolean
  placeholder?: string
  /** Tải ảnh lên máy chủ, trả về URL để chèn vào nội dung. Không truyền thì chỉ chèn bằng link. */
  onUploadImage?: (file: File) => Promise<string>
  /** Hiển thị ảnh của đề bài ngay sau khi chọn file; vẫn có thể mở chế độ Soạn để sửa Markdown. */
  visualImagePreview?: boolean
}

// Link ảnh hợp lệ: https://… hoặc ảnh đã tải lên máy chủ (/api/v1/…).
const isImageUrl = (url: string) => /^(https?:\/\/|\/api\/v1\/)\S+$/i.test(url.trim())

const TEMPLATE = `## 🎯 Hôm nay em học gì?
Em sẽ biết được **...**

## 📖 Nội dung chính
1. Ý thứ nhất
2. Ý thứ hai

> 💡 **Mẹo:** ...

## ⭐ Ghi nhớ
- ...
`

const TOOLS = [
  { id: 'bold', label: 'B', title: 'Chữ đậm' },
  { id: 'italic', label: 'I', title: 'Chữ nghiêng' },
  { id: 'h2', label: 'H2', title: 'Tiêu đề lớn' },
  { id: 'h3', label: 'H3', title: 'Tiêu đề nhỏ' },
  { id: 'ul', label: '•', title: 'Danh sách chấm' },
  { id: 'ol', label: '1.', title: 'Danh sách số' },
  { id: 'tip', label: '💡', title: 'Khung mẹo' },
  { id: 'warn', label: '⚠️', title: 'Khung chú ý' },
  { id: 'table', label: '▦', title: 'Bảng' },
  { id: 'link', label: '🔗', title: 'Liên kết' },
  { id: 'hr', label: '—', title: 'Đường kẻ ngang' },
] as const
type ToolId = (typeof TOOLS)[number]['id']

const btn = 'flex h-9 min-w-9 items-center justify-center rounded-lg px-2 text-sm font-bold text-[#526987] transition hover:bg-white hover:text-[#2465DE] hover:shadow-sm'

export default function LessonContentEditor({ value, onChange, compact = false, fillHeight = false, placeholder, onUploadImage, visualImagePreview = false }: Props) {
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState('')
  const height = compact ? 'min-h-[180px]' : 'min-h-[360px]'
  const ref = useRef<HTMLTextAreaElement>(null)
  const valueRef = useRef(value)
  useEffect(() => { valueRef.current = value }, [value])
  const [tab, setTab] = useState<'write' | 'preview'>(visualImagePreview && /!\[[^\]]*\]\([^)]*\)/.test(value) ? 'preview' : 'write')
  const [imageOpen, setImageOpen] = useState(false)
  const [imageUrl, setImageUrl] = useState('')
  const [imageAlt, setImageAlt] = useState('')

  /** Thay đoạn đang chọn bằng text mới, rồi đặt lại vùng chọn trong ô soạn. */
  function replace(start: number, end: number, text: string, selectFrom: number, selectTo: number) {
    onChange(value.slice(0, start) + text + value.slice(end))
    requestAnimationFrame(() => {
      ref.current?.focus()
      ref.current?.setSelectionRange(selectFrom, selectTo)
    })
  }

  /** Bọc chữ đang chọn, ví dụ **đậm**; chưa chọn thì chèn chữ mẫu và bôi đen nó. */
  function wrap(before: string, after: string, placeholder: string) {
    const el = ref.current
    if (!el) return
    const { selectionStart: s, selectionEnd: e } = el
    const text = value.slice(s, e) || placeholder
    replace(s, e, before + text + after, s + before.length, s + before.length + text.length)
  }

  /** Thêm tiền tố vào đầu mỗi dòng đang chọn (tiêu đề, danh sách, khung mẹo). */
  function prefixLines(prefix: (index: number) => string, placeholder: string) {
    const el = ref.current
    if (!el) return
    const lineStart = value.lastIndexOf('\n', el.selectionStart - 1) + 1
    const lineEnd = (() => { const i = value.indexOf('\n', el.selectionEnd); return i === -1 ? value.length : i })()
    const lines = (value.slice(lineStart, lineEnd) || placeholder).split('\n')
    const text = lines.map((line, i) => prefix(i) + line).join('\n')
    replace(lineStart, lineEnd, text, lineStart, lineStart + text.length)
  }

  /** Chèn một khối riêng (bảng, ảnh, đường kẻ) trên dòng mới. */
  function insertBlock(block: string) {
    const el = ref.current
    const at = el ? el.selectionEnd : value.length
    const before = at === 0 || value[at - 1] === '\n' ? (at === 0 || value[at - 2] === '\n' ? '' : '\n') : '\n\n'
    const text = `${before}${block}\n`
    replace(at, at, text, at + text.length, at + text.length)
  }

  function insertImage(event?: { preventDefault: () => void }) {
    event?.preventDefault()
    const url = imageUrl.trim()
    if (!isImageUrl(url)) return
    insertBlock(`![${imageAlt.trim().replace(/[[\]]/g, '')}](${url.replace(/\(/g, '%28').replace(/\)/g, '%29').replace(/\s/g, '%20')})`)
    setImageUrl('')
    setImageAlt('')
    setImageOpen(false)
    if (visualImagePreview) setTab('preview')
  }

  function showUploadedImage(url: string) {
    const current = valueRef.current.trimEnd()
    onChange(`${current}${current ? '\n\n' : ''}![](${url})`)
    setImageOpen(false)
    setImageUrl('')
    setTab('preview')
  }

  function runTool(id: ToolId) {
    switch (id) {
      case 'bold': return wrap('**', '**', 'chữ đậm')
      case 'italic': return wrap('*', '*', 'chữ nghiêng')
      case 'h2': return prefixLines(() => '## ', 'Tiêu đề')
      case 'h3': return prefixLines(() => '### ', 'Tiêu đề nhỏ')
      case 'ul': return prefixLines(() => '- ', 'Ý')
      case 'ol': return prefixLines((i) => `${i + 1}. `, 'Bước')
      case 'tip': return prefixLines((i) => (i === 0 ? '> 💡 **Mẹo:** ' : '> '), 'Nội dung mẹo')
      case 'warn': return prefixLines((i) => (i === 0 ? '> ⚠️ **Chú ý:** ' : '> '), 'Điều cần chú ý')
      case 'table': return insertBlock('| Cột 1 | Cột 2 |\n|---|---|\n| ... | ... |')
      case 'link': return wrap('[', '](https://)', 'chữ hiển thị')
      case 'hr': return insertBlock('---')
    }
  }

  return (
    <div className={`overflow-hidden rounded-2xl border border-[#D8E5F7] ${fillHeight ? 'flex h-full flex-col' : ''}`}>
      {/* Thanh công cụ */}
      <div className="flex flex-wrap items-center gap-1 border-b border-[#D8E5F7] bg-[#F7F9FE] p-2">
        {TOOLS.map((tool) => (
          <button key={tool.title} type="button" title={tool.title} aria-label={tool.title} onClick={() => { setTab('write'); runTool(tool.id) }} className={`${btn} ${tool.label === 'I' ? 'italic' : ''}`}>
            {tool.label}
          </button>
        ))}
        <button type="button" title="Chèn ảnh" aria-expanded={imageOpen} onClick={() => setImageOpen((open) => !open)} className={`${btn} gap-1 ${imageOpen ? 'bg-white text-[#2465DE] shadow-sm' : ''}`}>
          🖼️ <span className="hidden sm:inline">Ảnh</span>
        </button>
        {!compact && !value.trim() && (
          <button type="button" onClick={() => onChange(TEMPLATE)} className="ml-auto rounded-lg bg-[#EAF2FF] px-3 py-1.5 text-sm font-bold text-[#2465DE] hover:bg-[#DCE8FF]">
            ✨ Dùng mẫu
          </button>
        )}
        {/* Màn hình hẹp: chuyển qua lại Soạn / Xem trước */}
        <div className={`ml-auto flex rounded-lg bg-white p-0.5 shadow-sm ${visualImagePreview ? '' : 'lg:hidden'}`}>
          {(['write', 'preview'] as const).map((mode) => (
            <button key={mode} type="button" onClick={() => setTab(mode)} aria-pressed={tab === mode} className={`rounded-md px-3 py-1 text-sm font-bold ${tab === mode ? 'bg-[#2465DE] text-white' : 'text-[#526987]'}`}>
              {mode === 'write' ? 'Soạn' : 'Xem trước'}
            </button>
          ))}
        </div>
      </div>

      {/* Chèn ảnh bằng link (nằm trong form cha nên không dùng thẻ form lồng nhau) */}
      {imageOpen && (
        <div className="grid gap-2 border-b border-[#D8E5F7] bg-[#FFFCF2] p-3 sm:grid-cols-[1fr_1fr_auto]" onKeyDown={(event) => { if (event.key === 'Enter') insertImage(event) }}>
          <input autoFocus type="url" value={imageUrl} onChange={(event) => setImageUrl(event.target.value)} placeholder="Link ảnh: https://..." aria-label="Link ảnh" className="rounded-lg border border-[#D8E5F7] px-3 py-2 text-sm outline-none focus:border-[#2465DE]" />
          <input value={imageAlt} onChange={(event) => setImageAlt(event.target.value)} placeholder="Chú thích ảnh (hiện dưới ảnh)" aria-label="Chú thích ảnh" className="rounded-lg border border-[#D8E5F7] px-3 py-2 text-sm outline-none focus:border-[#2465DE]" />
          <button type="button" onClick={insertImage} disabled={!isImageUrl(imageUrl)} className="rounded-lg bg-[#2465DE] px-4 py-2 text-sm font-bold text-white hover:bg-blue-700 disabled:opacity-40">Chèn ảnh</button>
          {onUploadImage && (
            <label className="flex cursor-pointer items-center gap-2 text-sm font-bold text-[#2465DE] sm:col-span-3">
              <input
                type="file" accept="image/png,image/jpeg,image/webp" className="sr-only" disabled={uploading}
                onChange={async (event) => {
                  const file = event.target.files?.[0]
                  event.target.value = ''
                  if (!file) return
                  setUploading(true)
                  setUploadError('')
                  try {
                    const url = await onUploadImage(file)
                    if (visualImagePreview) showUploadedImage(url)
                    else setImageUrl(url)
                  } catch (cause) { setUploadError(cause instanceof Error ? cause.message : 'Không tải được ảnh.') } finally { setUploading(false) }
                }}
              />
              <span className="rounded-lg border border-dashed border-[#B9CEED] px-3 py-1.5 hover:bg-white">{uploading ? 'Đang tải ảnh…' : '📁 Hoặc chọn ảnh từ máy (PNG, JPG, WEBP)'}</span>
              {uploadError && <span role="alert" className="text-red-600">{uploadError}</span>}
            </label>
          )}
        </div>
      )}

      {/* Soạn + Xem trước */}
      <div className={`grid ${visualImagePreview && tab === 'preview' ? '' : 'lg:grid-cols-2'} ${fillHeight ? 'min-h-0 flex-1' : ''}`}>
        <textarea
          ref={ref} value={value} onChange={(event) => onChange(event.target.value)}
          aria-label="Nội dung bài (Markdown)" spellCheck={false}
          placeholder={placeholder ?? 'Gõ nội dung bài ở đây, hoặc bấm "✨ Dùng mẫu".\nDùng các nút phía trên để định dạng chữ, chèn ảnh, khung mẹo...'}
          className={`${fillHeight ? 'h-full min-h-0 resize-none' : `${height} resize-y`} w-full border-0 p-4 font-mono text-sm leading-6 text-[#193456] outline-none lg:border-r lg:border-[#D8E5F7] ${visualImagePreview && tab === 'preview' ? 'hidden' : tab === 'write' ? 'block' : 'hidden lg:block'}`}
        />
        <div className={`${fillHeight ? 'h-full min-h-0' : `max-h-[520px] ${height}`} overflow-y-auto bg-white p-5 ${tab === 'preview' ? 'block' : 'hidden lg:block'}`}>
          <p className="mb-3 text-xs font-extrabold uppercase tracking-wider text-[#91A2BA]">Xem trước</p>
          {value.trim() ? <LessonSections content={value} /> : <p className="text-[#91A2BA]">Nội dung sẽ hiện ở đây khi bắt đầu soạn.</p>}
        </div>
      </div>
    </div>
  )
}
