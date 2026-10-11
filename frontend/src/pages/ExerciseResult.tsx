import { useNavigate } from 'react-router-dom'

type ResultItem = {
  question: string
  answer: string
  chosen: string
  correct: boolean
  explanation: string
}

const demoResults: ResultItem[] = [
  { question: 'Bộ phận nào dùng để nhập chữ vào máy tính?', answer: 'Bàn phím', chosen: 'Bàn phím', correct: true, explanation: 'Bàn phím dùng để nhập chữ, số và lệnh vào máy tính.' },
  { question: 'Bộ phận nào hiển thị hình ảnh?', answer: 'Màn hình', chosen: 'Màn hình', correct: true, explanation: 'Màn hình giúp em nhìn thấy hình ảnh và nội dung đang làm việc.' },
  { question: 'Bộ phận nào giúp điều khiển con trỏ?', answer: 'Chuột', chosen: 'Bàn phím', correct: false, explanation: 'Chuột máy tính giúp di chuyển con trỏ, nháy chọn và kéo thả.' },
  { question: 'Thiết bị nào phát ra âm thanh?', answer: 'Loa', chosen: 'Loa', correct: true, explanation: 'Loa phát âm thanh từ máy tính.' },
  { question: 'Bộ phận nào xử lý thông tin?', answer: 'Thân máy', chosen: 'Thân máy', correct: true, explanation: 'Thân máy chứa các bộ phận quan trọng để xử lý thông tin.' },
]

function ExerciseResult() {
  const navigate = useNavigate()
  const score = demoResults.filter((item) => item.correct).length
  const percentage = Math.round((score / demoResults.length) * 100)
  const message = percentage === 100 ? 'Xuất sắc! Em đã trả lời đúng tất cả.' : percentage >= 80 ? 'Làm tốt lắm! Em đã nắm khá chắc bài học.' : percentage >= 60 ? 'Cố gắng tốt! Em hãy xem lại các câu chưa đúng nhé.' : 'Không sao cả! Mình cùng ôn lại bài rồi thử lại nhé.'

  return (
    <div className="min-h-screen w-full bg-[#F3F7FE] px-4 py-5 sm:px-7 lg:px-10 xl:px-12">
      <header className="mb-7 flex flex-wrap items-center gap-4">
        <button onClick={() => navigate('/lessons/computer-parts')} className="rounded-2xl border border-[#D8E5F7] bg-white px-5 py-3.5 font-bold text-[#2465DE] hover:bg-[#F4F8FF]">← Về bài học</button>
        <div><p className="text-sm font-extrabold uppercase tracking-[0.16em] text-[#2465DE]">TỔNG KẾT LUYỆN TẬP</p><h1 className="mt-1 text-3xl font-black text-[#193456] sm:text-4xl">Kết quả bài tập</h1></div>
      </header>

      <section className="grid gap-6 xl:grid-cols-[minmax(0,1.2fr)_minmax(360px,0.8fr)]">
        <div className="rounded-3xl border border-[#D8E5F7] bg-white p-6 shadow-sm sm:p-9">
          <div className="flex flex-col items-center gap-6 text-center sm:flex-row sm:text-left">
            <div className="flex h-36 w-36 shrink-0 flex-col items-center justify-center rounded-full border-[10px] border-[#DCE9FF] bg-[#F3F7FE]">
              <span className="text-4xl font-black text-[#2465DE]">{score}/{demoResults.length}</span><span className="mt-1 text-sm font-bold text-[#5A7192]">câu đúng</span>
            </div>
            <div><p className="text-sm font-extrabold uppercase tracking-wider text-[#2465DE]">ĐIỂM CỦA EM</p><h2 className="mt-2 text-3xl font-black text-[#193456] sm:text-4xl">{percentage}% hoàn thành</h2><p className="mt-3 max-w-2xl text-lg font-semibold leading-7 text-[#5A7192]">{message}</p><div className="mt-4 flex justify-center gap-2 text-3xl sm:justify-start">{[1, 2, 3].map((star) => <span key={star} className={percentage >= star * 34 ? 'text-amber-400' : 'text-slate-200'}>★</span>)}</div></div>
          </div>
          <div className="mt-8 grid gap-4 sm:grid-cols-3">
            <div className="rounded-2xl bg-emerald-50 p-5"><p className="text-sm font-bold text-emerald-700">Trả lời đúng</p><p className="mt-1 text-3xl font-black text-emerald-800">{score}</p></div>
            <div className="rounded-2xl bg-red-50 p-5"><p className="text-sm font-bold text-red-700">Cần xem lại</p><p className="mt-1 text-3xl font-black text-red-800">{demoResults.length - score}</p></div>
            <div className="rounded-2xl bg-[#EAF2FF] p-5"><p className="text-sm font-bold text-[#2465DE]">Thời gian</p><p className="mt-1 text-3xl font-black text-[#193456]">5 phút</p></div>
          </div>
          <div className="mt-8 flex flex-col gap-3 sm:flex-row">
            <button onClick={() => navigate('/lessons/computer-parts/exercise')} className="rounded-2xl bg-[#2465DE] px-6 py-4 font-extrabold text-white hover:bg-blue-700">Làm lại bài tập ↻</button>
            <button onClick={() => navigate('/lessons/computer-parts')} className="rounded-2xl border border-[#D8E5F7] bg-white px-6 py-4 font-extrabold text-[#2465DE] hover:bg-[#F4F8FF]">Ôn lại kiến thức</button>
          </div>
        </div>

        <aside className="rounded-3xl border border-[#D8E5F7] bg-white p-6 shadow-sm sm:p-8">
          <div className="flex items-center gap-4"><div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-[#EAF2FF] text-4xl">🤖</div><div><h2 className="text-2xl font-black text-[#193456]">Tí Bot nhận xét</h2><p className="mt-1 font-semibold text-[#5A7192]">Cùng em tiến bộ mỗi ngày</p></div></div>
          <div className="mt-5 rounded-2xl bg-[#EAF2FF] p-5"><p className="font-bold leading-7 text-[#193456]">{message}</p><p className="mt-2 leading-6 text-[#5A7192]">Hãy đọc phần giải thích bên dưới để nhớ lâu hơn nhé!</p></div>
          <h3 className="mt-6 text-lg font-black text-[#193456]">Gợi ý ôn tập</h3>
          <ul className="mt-3 space-y-3 text-sm font-semibold leading-6 text-[#5A7192]"><li className="flex gap-3"><span>💡</span><span>Gọi tên và nêu công dụng của từng bộ phận máy tính.</span></li><li className="flex gap-3"><span>👀</span><span>Quan sát hình minh họa trước khi chọn đáp án.</span></li><li className="flex gap-3"><span>🔁</span><span>Làm lại bài tập để củng cố kiến thức.</span></li></ul>
        </aside>
      </section>

      <section className="mt-6 rounded-3xl border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-8">
        <div className="mb-5"><h2 className="text-2xl font-black text-[#193456] sm:text-3xl">Chi tiết từng câu</h2><p className="mt-1 font-semibold text-[#5A7192]">Xem đáp án và lời giải để hiểu rõ hơn.</p></div>
        <div className="space-y-4">
          {demoResults.map((item, index) => <article key={item.question} className="rounded-2xl border border-[#E0EAF8] p-4 sm:p-5">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-start">
              <span className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl text-lg font-black ${item.correct ? 'bg-emerald-50 text-emerald-700' : 'bg-red-50 text-red-700'}`}>{item.correct ? '✓' : '!'}</span>
              <div className="min-w-0 flex-1"><h3 className="text-lg font-extrabold text-[#193456]">Câu {index + 1}. {item.question}</h3><p className="mt-2 text-sm font-semibold text-[#5A7192]">Em chọn: <span className={item.correct ? 'text-emerald-700' : 'text-red-700'}>{item.chosen}</span></p>{!item.correct && <p className="mt-1 text-sm font-bold text-emerald-700">Đáp án đúng: {item.answer}</p>}<p className="mt-3 rounded-xl bg-[#F7F9FE] p-3 text-sm leading-6 text-[#526987]">{item.explanation}</p></div>
              <span className={`self-start rounded-full px-3 py-1.5 text-xs font-extrabold ${item.correct ? 'bg-emerald-50 text-emerald-700' : 'bg-red-50 text-red-700'}`}>{item.correct ? 'Chính xác' : 'Cần ôn lại'}</span>
            </div>
          </article>)}
        </div>
      </section>
    </div>
  )
}

export default ExerciseResult
