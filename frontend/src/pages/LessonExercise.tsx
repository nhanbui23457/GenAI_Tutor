
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

type Question =
  | {
      type: 'select-area'
      title: string
      options: string[]
      answer: string
    }
  | {
      type: 'drag-sort'
      title: string
      steps: string[]
      answer: string[]
    }
  | {
      type: 'quiz'
      title: string
      options: string[]
      answer: string
    }

const questions: Question[] = [
  {
    type: 'select-area',
    title: 'Em hãy tìm thư mục “Bài học”.',
    options: ['Máy tính', 'Bài học', 'Tranh của em', 'Thùng rác'],
    answer: 'Bài học',
  },
  {
    type: 'drag-sort',
    title: 'Sắp xếp các bước mở thư mục.',
    steps: [
      'Nháy đúp chuột để mở.',
      'Đưa con trỏ vào thư mục.',
      'Tìm thư mục Bài học.',
    ],
    answer: [
      'Tìm thư mục Bài học.',
      'Đưa con trỏ vào thư mục.',
      'Nháy đúp chuột để mở.',
    ],
  },
  {
    type: 'quiz',
    title: 'Thiết bị nào giúp em nhìn thấy chữ và hình ảnh?',
    options: ['Chuột', 'Bàn phím', 'Màn hình', 'Máy quét'],
    answer: 'Màn hình',
  },
  {
    type: 'quiz',
    title: 'Thư mục dùng để làm gì?',
    options: [
      'Chứa và sắp xếp tệp',
      'In tài liệu',
      'Di chuyển con trỏ',
      'Tắt màn hình',
    ],
    answer: 'Chứa và sắp xếp tệp',
  },
  {
    type: 'quiz',
    title: 'Muốn mở một thư mục, em thường làm gì?',
    options: [
      'Nhấn một lần vào bàn phím',
      'Nháy đúp chuột vào thư mục',
      'Tắt máy tính',
      'Rút dây điện',
    ],
    answer: 'Nháy đúp chuột vào thư mục',
  },
]

function LessonExercise() {
  const navigate = useNavigate()
  const [index, setIndex] = useState(0)
  const [selected, setSelected] = useState('')
  const [order, setOrder] = useState<string[]>([
    ...questions[1].type === 'drag-sort'
      ? questions[1].steps
      : [],
  ])
  const [dragIndex, setDragIndex] = useState<number | null>(null)
  const [attempts, setAttempts] = useState(0)
  const [checked, setChecked] = useState(false)
  const [correct, setCorrect] = useState(false)
  const [stars, setStars] = useState(0)
  const [hintLevel, setHintLevel] = useState(0)

  const question = questions[index]

  const resetQuestion = (nextIndex: number) => {
    setIndex(nextIndex)
    setSelected('')
    setAttempts(0)
    setChecked(false)
    setCorrect(false)
    setHintLevel(0)
    setDragIndex(null)

    const next = questions[nextIndex]
    setOrder(
      next.type === 'drag-sort' ? [...next.steps] : [],
    )
  }

  const checkAnswer = () => {
    if (checked) return

    const answer =
      question.type === 'drag-sort'
        ? order.join('|')
        : selected

    if (!answer) return

    const expected =
      question.type === 'drag-sort'
        ? question.answer.join('|')
        : question.answer

    const isCorrect = answer === expected
    const nextAttempts = attempts + 1

    setAttempts(nextAttempts)
    setChecked(true)
    setCorrect(isCorrect)

    if (isCorrect) {
      setStars((previous) => previous + 1)
      setHintLevel(3)
    } else {
      setHintLevel(Math.min(nextAttempts, 3))
    }
  }

  const moveCard = (from: number, to: number) => {
    if (checked || from === to) return

    setOrder((previous) => {
      const updated = [...previous]
      const [item] = updated.splice(from, 1)
      updated.splice(to, 0, item)
      return updated
    })
  }

  const botMessage = correct
    ? 'Giỏi lắm! Em đã trả lời đúng. Chúng mình tiếp tục nhé!'
    : !checked
      ? hintLevel === 0
        ? 'Em hãy quan sát thật kĩ rồi thử trả lời nhé. Nếu cần, Tí Bot sẽ gợi ý.'
        : hintLevel === 1
          ? 'Mức 1 — Quan sát: Hãy nhìn kĩ tên và hình dạng của từng lựa chọn.'
          : hintLevel === 2
            ? 'Mức 2 — Nghĩ thử: Em hãy nhớ lại chức năng của từng bộ phận.'
            : 'Mức 3 — Hiểu bài: Hãy nghĩ về đáp án phù hợp nhất với câu hỏi.'
      : attempts >= 3
        ? `Đáp án đúng là: ${question.answer}. Em cùng Tí Bot ghi nhớ nhé!`
        : 'Chưa đúng rồi, mình thử lại nhé! Em hãy đọc lại câu hỏi và chọn đáp án khác.'

  return (
    <div className="min-h-screen bg-[#F3F7FE] px-4 py-5 text-[#193456] sm:px-8 lg:px-12">
      <header className="mb-6 flex flex-wrap items-center justify-between gap-4 rounded-2xl bg-white p-4">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#2864E8] text-2xl text-white">
            🎓
          </div>
          <div>
            <div className="text-xl font-black">AI Tutor</div>
            <div className="text-sm font-semibold text-[#5A7192]">
              Tin học lớp 3
            </div>
          </div>
        </div>

        <div className="rounded-xl bg-[#FFF4D6] px-4 py-3 font-extrabold text-[#9B5A00]">
          ⭐ {stars} sao
        </div>
      </header>

      <div className="mb-5 flex flex-wrap items-center gap-4">
        <button
          onClick={() => navigate('/lessons/computer-parts')}
          className="rounded-2xl border border-[#D8E5F7] bg-white px-5 py-4 font-extrabold text-[#2465DE]"
        >
          ← Quay lại
        </button>

        <div className="flex-1">
          <h1 className="text-2xl font-black">
            Thư mục và tệp
          </h1>
          <p className="font-semibold text-[#5A7192]">
            Làm bài tập • Cùng Tí Bot khám phá
          </p>
        </div>

        <div className="min-w-32">
          <div className="mb-2 font-extrabold text-[#2465DE]">
            Câu {index + 1}/{questions.length}
          </div>
          <div className="h-2.5 overflow-hidden rounded-full bg-[#E1EAF7]">
            <div
              className="h-full rounded-full bg-[#2864E8] transition-all"
              style={{
                width: `${((index + 1) / questions.length) * 100}%`,
              }}
            />
          </div>
        </div>
      </div>

      <div className="grid items-stretch gap-6 lg:grid-cols-[minmax(0,1.6fr)_minmax(320px,1fr)]">
        <main className="rounded-[26px] border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-6">
          <div className="mb-5 flex items-center justify-between gap-3">
            <span className="font-extrabold text-[#2465DE]">
              {question.type === 'select-area'
                ? 'Bấm vào một vùng trên hình'
                : question.type === 'drag-sort'
                  ? 'Kéo thả để sắp xếp'
                  : 'Chọn một đáp án'}
            </span>

            <button
              onClick={() =>
                window.speechSynthesis?.speak(
                  new SpeechSynthesisUtterance(question.title),
                )
              }
              className="rounded-xl border border-[#D8E5F7] px-4 py-3 font-bold text-[#2465DE]"
            >
              🔊 Đọc to
            </button>
          </div>

          <h2 className="mb-6 text-2xl font-black leading-snug sm:text-3xl">
            {question.title}
          </h2>

          {question.type === 'select-area' && (
            <div className="rounded-2xl border-[5px] border-[#173D68] bg-[#DDEEFF] p-3">
              <div className="mb-3 rounded-lg bg-white px-3 py-2 font-bold text-[#5A7192]">
                Máy tính của Minh
              </div>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                {question.options.map((option, i) => (
                  <button
                    key={option}
                    disabled={checked}
                    onClick={() => setSelected(option)}
                    className={`flex min-h-28 flex-col items-center justify-center gap-2 rounded-2xl border-2 p-3 font-extrabold transition ${
                      selected === option
                        ? 'border-[#2465DE] bg-[#EAF2FF] text-[#2465DE]'
                        : 'border-[#D8E5F7] bg-white hover:border-[#83B9FF]'
                    }`}
                  >
                    <span className="text-4xl">
                      {['🖥️', '📁', '🖼️', '🗑️'][i]}
                    </span>
                    {option}
                  </button>
                ))}
              </div>
            </div>
          )}

          {question.type === 'drag-sort' && (
            <div>
              <div className="mb-4 rounded-xl bg-[#FFF4D6] p-4 font-semibold">
                ☝️ Kéo từng thẻ vào đúng thứ tự từ trên xuống dưới.
              </div>

              <div className="space-y-3">
                {order.map((step, i) => (
                  <div
                    key={step}
                    draggable={!checked}
                    onDragStart={() => setDragIndex(i)}
                    onDragOver={(event) => event.preventDefault()}
                    onDrop={() => {
                      if (dragIndex !== null) {
                        moveCard(dragIndex, i)
                      }
                      setDragIndex(null)
                    }}
                    className={`flex cursor-grab items-center gap-3 rounded-2xl border border-[#D8E5F7] bg-white p-4 ${
                      dragIndex === i ? 'border-[#2465DE] bg-[#EAF2FF]' : ''
                    }`}
                  >
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#EAF2FF] font-black text-[#2465DE]">
                      {i + 1}
                    </span>
                    <span className="text-xl">⠿</span>
                    <span className="font-bold">{step}</span>
                  </div>
                ))}
              </div>
              <p className="mt-3 text-sm text-[#5A7192]">
                Trên máy tính, kéo thẻ và thả vào vị trí mới.
              </p>
            </div>
          )}

          {question.type === 'quiz' && (
            <div className="grid gap-3 sm:grid-cols-2">
              {question.options.map((option, i) => (
                <button
                  key={option}
                  disabled={checked}
                  onClick={() => setSelected(option)}
                  className={`flex min-h-20 items-center gap-3 rounded-2xl border-2 p-4 text-left font-extrabold transition ${
                    selected === option
                      ? 'border-[#2465DE] bg-[#EAF2FF] text-[#2465DE]'
                      : 'border-[#D8E5F7] bg-white hover:bg-[#F5F8FE]'
                  }`}
                >
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[#F1F5FC]">
                    {String.fromCharCode(65 + i)}
                  </span>
                  {option}
                </button>
              ))}
            </div>
          )}

          {checked && (
            <div
              className={`mt-5 rounded-xl p-4 font-bold ${
                correct
                  ? 'bg-[#E7F5ED] text-[#218257]'
                  : 'bg-[#FFF1EB] text-[#C9472B]'
              }`}
            >
              {correct
                ? '✓ Chính xác! Em làm tốt lắm.'
                : attempts >= 3
                  ? `Đáp án đúng: ${question.answer}`
                  : '✕ Chưa đúng. Em hãy xem gợi ý của Tí Bot rồi thử lại nhé.'}
            </div>
          )}

          <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
            <span className="font-semibold text-[#5A7192]">
              {checked
                ? correct
                  ? 'Em đã hoàn thành câu này.'
                  : `Đã thử ${attempts}/3 lần`
                : 'Chọn đáp án rồi bấm Kiểm tra.'}
            </span>

            {!checked ? (
              <button
                onClick={checkAnswer}
                disabled={
                  question.type === 'drag-sort'
                    ? false
                    : !selected
                }
                className="rounded-2xl bg-[#2864E8] px-6 py-4 font-extrabold text-white disabled:cursor-not-allowed disabled:opacity-40"
              >
                ✓ Kiểm tra
              </button>
            ) : correct || attempts >= 3 ? (
              <button
                onClick={() => {
                  if (index < questions.length - 1) {
                    resetQuestion(index + 1)
                  } else {
                    navigate('/lessons/computer-parts')
                  }
                }}
                className="rounded-2xl bg-[#2864E8] px-6 py-4 font-extrabold text-white"
              >
                {index < questions.length - 1
                  ? 'Câu tiếp theo →'
                  : 'Hoàn thành ✓'}
              </button>
            ) : (
              <button
                onClick={() => {
                  setChecked(false)
                  setSelected('')
                  setHintLevel(Math.min(attempts, 3))
                }}
                className="rounded-2xl bg-[#2864E8] px-6 py-4 font-extrabold text-white"
              >
                ↻ Thử lại
              </button>
            )}
          </div>
        </main>

        <aside className="flex flex-col rounded-[26px] border border-[#D8E5F7] bg-white p-5 shadow-sm sm:p-6">
          <div className="flex items-center gap-3">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#EAF2FF] text-4xl">
              🤖
            </div>
            <div>
              <h2 className="text-xl font-black sm:text-2xl">
                Tí Bot đồng hành
              </h2>
              <p className="font-bold text-[#218257]">
                ● Cùng em học từng bước
              </p>
            </div>
          </div>

          <div className={`mt-5 rounded-2xl p-5 ${
            checked && !correct ? 'bg-[#FFF4D6]' : 'bg-[#EAF2FF]'
          }`}>
            <h3 className="text-lg font-black">
              {correct
                ? 'Tuyệt vời! Em làm đúng rồi!'
                : checked
                  ? 'Mình cùng thử lại nhé!'
                  : 'Minh ơi, em thử làm câu này nhé!'}
            </h3>
            <p className="mt-2 leading-6 text-[#5A7192]">
              {botMessage}
            </p>
          </div>

          <div className="mt-5">
            <h3 className="mb-3 font-black text-[#B96A00]">
              💡 Tí Bot gợi ý từng bước
            </h3>
            <div className="grid grid-cols-3 gap-2">
              {['Quan sát', 'Nghĩ thử', 'Hiểu bài'].map((label, i) => (
                <button
                  key={label}
                  onClick={() => setHintLevel(i + 1)}
                  className={`rounded-xl px-2 py-3 text-sm font-bold ${
                    hintLevel === i + 1
                      ? 'bg-[#FFF0C7] text-[#9B5A00]'
                      : 'bg-[#F1F5FC] text-[#5A7192]'
                  }`}
                >
                  {i + 1}. {label}
                </button>
              ))}
            </div>
          </div>

          <p className="mt-5 font-semibold text-[#5A7192]">
            ♡ Không cần vội. Em cứ thử nhé!
          </p>

          <div className="mt-auto grid grid-cols-2 gap-3 pt-6">
            <button
              onClick={() => setHintLevel((level) => Math.min(level + 1, 3))}
              className="rounded-xl bg-[#FFF4D6] px-3 py-4 font-extrabold text-[#9B5A00]"
            >
              💡 Gợi ý thêm
            </button>
            <button
              onClick={() =>
                window.speechSynthesis?.speak(
                  new SpeechSynthesisUtterance(botMessage),
                )
              }
              className="rounded-xl border border-[#D8E5F7] px-3 py-4 font-extrabold text-[#2465DE]"
            >
              🔊 Nói lại nhé
            </button>
          </div>
        </aside>
      </div>
    </div>
  )
}

export default LessonExercise
