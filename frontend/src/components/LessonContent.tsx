import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { apiUrl } from '../lib/api'

type HastNode = { type?: string; value?: string; children?: HastNode[] }
const textOf = (node: HastNode | undefined): string => node?.value ?? (node?.children ?? []).map(textOf).join('')
const isWarning = (node: unknown) => /^\s*(⚠️|⚠|❗|chú ý|lưu ý)/i.test(textOf(node as HastNode))
const isTextbookPage = (src: unknown): src is string =>
  typeof src === 'string' && /^\/api\/v1\/curriculum\/[3-5]\/(?:CD|CTST|KNTT)\/[A-Za-z0-9-]+\/pages\/\d+$/.test(src)

/*
 * Hiển thị nội dung bài học viết bằng Markdown, kiểu dành cho học sinh tiểu học:
 * chữ to, ảnh bo góc có chú thích, khung mẹo (> ...) có màu, bảng dễ đọc.
 * react-markdown không chạy HTML thô và chặn link nguy hiểm (javascript:, data:…),
 * nên nội dung do giáo viên nhập vẫn an toàn khi hiển thị.
 */
export default function LessonContent({ content }: { content: string }) {
  return (
    <div className="min-w-0 break-words text-[17px] leading-8 text-[#193456]">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          h1: ({ children }) => <h1 className="mb-3 mt-6 text-3xl font-black first:mt-0">{children}</h1>,
          h2: ({ children }) => <h2 className="mb-3 mt-6 text-2xl font-black text-[#2465DE] first:mt-0">{children}</h2>,
          h3: ({ children }) => <h3 className="mb-2 mt-5 text-xl font-extrabold first:mt-0">{children}</h3>,
          p: ({ children }) => <p className="mb-4 last:mb-0">{children}</p>,
          strong: ({ children }) => <strong className="font-extrabold text-[#193456]">{children}</strong>,
          em: ({ children }) => <em className="italic text-[#526987]">{children}</em>,
          ul: ({ children }) => <ul className="mb-4 list-disc space-y-1.5 pl-6 marker:text-[#2465DE]">{children}</ul>,
          ol: ({ children }) => <ol className="mb-4 list-decimal space-y-1.5 pl-6 marker:font-black marker:text-[#2465DE]">{children}</ol>,
          li: ({ children }) => <li className="pl-1">{children}</li>,
          // Khung mẹo (> 💡 …) màu vàng, khung chú ý (> ⚠️ …) màu đỏ nhạt — khớp nút chèn trong trình soạn.
          blockquote: ({ children, node }) => (
            <blockquote className={`my-5 rounded-2xl border-2 px-5 py-4 [&>p]:mb-1 ${isWarning(node) ? 'border-rose-200 bg-rose-50 text-rose-800' : 'border-amber-200 bg-[#FFF8E6] text-[#7A5A00]'}`}>
              {children}
            </blockquote>
          ),
          img: ({ src, alt }) => (
            <figure className={`my-5 ${isTextbookPage(src) ? 'overflow-x-auto' : ''}`}>
              <img
                src={typeof src === 'string' ? apiUrl(src) : undefined}
                alt={alt ?? ''}
                loading="lazy"
                className={isTextbookPage(src)
                  ? 'min-w-[700px] w-full max-w-none rounded-2xl border border-[#E0EAF8] shadow-sm'
                  : 'mx-auto max-h-[420px] rounded-2xl border border-[#E0EAF8] object-contain shadow-sm'}
              />
              {alt && <figcaption className="mt-2 text-center text-sm font-semibold text-[#5A7192]">{alt}</figcaption>}
            </figure>
          ),
          a: ({ children, href }) => (
            <a href={typeof href === 'string' ? apiUrl(href) : undefined} target="_blank" rel="noopener noreferrer" className="font-bold text-[#2465DE] underline underline-offset-2">{children}</a>
          ),
          table: ({ children }) => (
            <div className="my-5 overflow-x-auto rounded-2xl border border-[#D8E5F7]">
              <table className="w-full border-collapse text-left text-base">{children}</table>
            </div>
          ),
          th: ({ children }) => <th className="bg-[#EAF2FF] px-4 py-2.5 font-extrabold text-[#193456]">{children}</th>,
          td: ({ children }) => <td className="border-t border-[#E8EFF9] px-4 py-2.5">{children}</td>,
          code: ({ children }) => <code className="rounded-md bg-[#F1F5FC] px-1.5 py-0.5 font-mono text-[0.9em] text-[#2465DE]">{children}</code>,
          pre: ({ children }) => <pre className="my-4 overflow-x-auto rounded-2xl bg-[#F1F5FC] p-4 [&_code]:bg-transparent [&_code]:p-0">{children}</pre>,
          hr: () => <hr className="my-6 border-t-2 border-dashed border-[#D8E5F7]" />,
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  )
}
