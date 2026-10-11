import { useState, type FormEvent } from 'react'

type Message = {
  id: number
  role: 'user' | 'assistant'
  content: string
}

const suggestions = [
  'Máy tính gồm những bộ phận nào?',
  'Giải thích Internet là gì?',
  'Làm sao để sử dụng máy tính an toàn?',
  'Hãy đố em một câu hỏi Tin học!',
]

function getDemoAnswer(question: string) {
  const text = question.toLocaleLowerCase('vi')

  if (text.includes('bộ phận') || text.includes('máy tính gồm')) {
    return 'Máy tính để bàn thường có màn hình, thân máy, bàn phím và chuột. Màn hình giúp em xem thông tin, bàn phím dùng để nhập chữ, chuột giúp điều khiển con trỏ và thân máy xử lý dữ liệu. Em thử kể tên 4 bộ phận này nhé! 😊'
  }

  if (text.includes('internet')) {
    return 'Internet là mạng kết nối nhiều máy tính và thiết bị trên khắp thế giới. Nhờ Internet, em có thể tìm kiếm thông tin, học trực tuyến và trao đổi với mọi người. Khi dùng Internet, em nhớ hỏi người lớn nếu gặp nội dung lạ nhé!'
  }

  if (text.includes('an toàn') || text.includes('bảo vệ')) {
    return 'Để an toàn khi dùng máy tính, em hãy ngồi đúng tư thế, nghỉ mắt thường xuyên, không chia sẻ mật khẩu và không tự ý cung cấp thông tin cá nhân cho người lạ. Nếu gặp điều khiến em lo lắng trên mạng, hãy báo với người lớn đáng tin cậy.'
  }

  if (text.includes('đố') || text.includes('câu hỏi')) {
    return 'Câu đố dành cho em đây! ⭐ Bộ phận nào thường được dùng để di chuyển con trỏ trên màn hình: A. Màn hình, B. Chuột, hay C. Loa? Em hãy nhập A, B hoặc C nhé!'
  }

  return 'Câu hỏi hay đấy! 😊 Em hãy cho gia sư biết em đang học lớp mấy hoặc nói rõ hơn phần em chưa hiểu nhé. Gia sư sẽ giúp em chia vấn đề thành những bước nhỏ, dễ hiểu hơn.'
}

export default function AITutor() {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 1,
      role: 'assistant',
      content: 'Chào em! 👋 Cô Tí Bot sẵn sàng giúp em học Tin học. Em muốn tìm hiểu điều gì hôm nay?',
    },
  ])
  const [input, setInput] = useState('')

  function sendMessage(content: string) {
    const question = content.trim()
    if (!question) return

    const userMessage: Message = {
      id: Date.now(),
      role: 'user',
      content: question,
    }

    const answer: Message = {
      id: Date.now() + 1,
      role: 'assistant',
      content: getDemoAnswer(question),
    }

    setMessages((previous) => [...previous, userMessage, answer])
    setInput('')
  }

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    sendMessage(input)
  }

  return (
    <main className="w-full px-4 py-6 sm:px-7 lg:px-10 xl:px-12">
      <header className="mb-6">
        <p className="font-bold text-[#2465DE]">BẠN ĐỒNG HÀNH HỌC TẬP</p>
        <h1 className="mt-2 text-3xl font-black text-[#193456] sm:text-4xl">Gia sư AI</h1>
        <p className="mt-2 text-[#5A7192]">
          Hỏi bài, khám phá kiến thức và luyện tập theo cách của em.
        </p>
      </header>

      <section className="mx-auto flex h-[min(680px,75vh)] min-h-[500px] w-full max-w-5xl flex-col overflow-hidden rounded-3xl border border-[#D8E5F7] bg-white shadow-sm">
        <div className="flex items-center gap-3 border-b border-[#E7EEF8] bg-[#F8FAFF] p-4 sm:p-5">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EAF2FF] text-3xl">
            🤖
          </div>
          <div>
            <h2 className="font-black text-[#193456]">Tí Bot</h2>
            <p className="text-sm font-medium text-[#24734B]">Gia sư Tin học · Chế độ demo</p>
          </div>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">
          {messages.map((message) => (
            <div
              key={message.id}
              className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-[88%] whitespace-pre-wrap rounded-2xl px-4 py-3 leading-7 sm:max-w-[75%] ${
                  message.role === 'user'
                    ? 'rounded-br-md bg-[#2465DE] text-white'
                    : 'rounded-bl-md bg-[#F0F5FD] text-[#193456]'
                }`}
              >
                {message.content}
              </div>
            </div>
          ))}
        </div>

        <div className="border-t border-[#E7EEF8] p-4 sm:p-5">
          <p className="mb-3 text-xs font-extrabold uppercase tracking-wide text-[#5A7192]">
            Gợi ý câu hỏi
          </p>
          <div className="mb-4 flex flex-wrap gap-2">
            {suggestions.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => sendMessage(suggestion)}
                className="rounded-full border border-[#D8E5F7] px-3 py-2 text-left text-xs font-bold text-[#2465DE] hover:bg-[#EAF2FF] sm:text-sm"
              >
                {suggestion}
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="flex items-center gap-2">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Nhập câu hỏi của em..."
              aria-label="Tin nhắn gửi gia sư AI"
              className="min-w-0 flex-1 rounded-xl border border-[#D8E5F7] px-4 py-3 outline-none focus:border-[#2465DE] focus:ring-2 focus:ring-[#2465DE]/20"
            />
            <button
              type="submit"
              disabled={!input.trim()}
              className="rounded-xl bg-[#2465DE] px-4 py-3 font-bold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              Gửi
            </button>
          </form>
        </div>
      </section>
    </main>
  )
}