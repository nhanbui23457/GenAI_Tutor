import { useMemo, useState } from 'react';
import ExerciseQuestionRenderer from '../components/exercises/ExerciseQuestionRenderer';
import type { ExerciseAnswer, ExerciseQuestion } from '../components/exercises/types';

const questions: ExerciseQuestion[] = [
  { id: 'q1', type: 'multiple-choice', title: 'Thiết bị nào là thiết bị ra?', instruction: 'Chọn một đáp án', options: ['Chuột', 'Bàn phím', 'Màn hình', 'Máy quét'], answer: 'Màn hình', explanation: 'Màn hình hiển thị chữ và hình ảnh từ máy tính để em nhìn thấy.' },
  { id: 'q2', type: 'drag-and-drop', title: 'Sắp xếp các bước mở thư mục.', instruction: 'Kéo thả để sắp xếp', items: ['Tìm thư mục Bài học.', 'Đưa con trỏ vào thư mục.', 'Nháy đúp chuột để mở.'], answer: ['Tìm thư mục Bài học.', 'Đưa con trỏ vào thư mục.', 'Nháy đúp chuột để mở.'], explanation: 'Tìm thư mục trước, đưa con trỏ vào thư mục rồi nháy đúp chuột để mở.' },
  { id: 'q3', type: 'true-false', title: 'Bàn phím dùng để nhập chữ và số vào máy tính.', answer: 'Đúng', explanation: 'Đúng rồi! Bàn phím là thiết bị nhập.' },
  { id: 'q4', type: 'image-selection', title: 'Chọn bộ phận dùng để nhập chữ vào máy tính.', imageOptions: [{ id: 'screen', label: 'Màn hình', emoji: '🖥️' }, { id: 'case', label: 'Thân máy', emoji: '🗄️' }, { id: 'keyboard', label: 'Bàn phím', emoji: '⌨️' }, { id: 'mouse', label: 'Chuột', emoji: '🖱️' }], answer: 'keyboard', explanation: 'Bàn phím giúp em nhập chữ và số.' },
  { id: 'q5', type: 'matching', title: 'Ghép mỗi bộ phận với chức năng phù hợp.', pairs: [{ left: 'Màn hình', right: 'Hiển thị thông tin' }, { left: 'Bàn phím', right: 'Nhập chữ và số' }, { left: 'Chuột', right: 'Điều khiển con trỏ' }], answer: ['Hiển thị thông tin', 'Nhập chữ và số', 'Điều khiển con trỏ'], explanation: 'Mỗi bộ phận có chức năng riêng.' },
  { id: 'q6', type: 'fill-answer', title: 'Bộ phận nào giúp em nhập chữ và số vào máy tính?', answer: 'bàn phím', explanation: 'Đáp án là bàn phím.' },
  { id: 'q7', type: 'sequence-order', title: 'Sắp xếp các thao tác sử dụng máy tính đúng trình tự.', items: ['Tắt máy đúng cách khi sử dụng xong', 'Ngồi ngay ngắn trước máy tính', 'Bật máy tính'], answer: ['Ngồi ngay ngắn trước máy tính', 'Bật máy tính', 'Tắt máy đúng cách khi sử dụng xong'], explanation: 'Chuẩn bị tư thế, bật máy, rồi tắt máy đúng cách.' },
  { id: 'q8', type: 'scenario', title: 'Em cần gõ tên mình vào máy tính. Em sẽ làm gì?', scenario: 'Minh muốn gõ tên của mình vào một trang soạn thảo nhưng chưa biết dùng bộ phận nào.', options: ['Dùng bàn phím để gõ tên', 'Dùng màn hình để gõ tên', 'Rút dây nguồn máy tính'], answer: 'Dùng bàn phím để gõ tên', explanation: 'Bàn phím là thiết bị dùng để nhập chữ và số.' },
];

const labels: Record<ExerciseQuestion['type'], string> = {
  'multiple-choice': 'Chọn một đáp án', 'true-false': 'Đúng hay sai?', 'image-selection': 'Chọn trên hình', matching: 'Nối / ghép cặp', 'drag-and-drop': 'Kéo thả để sắp xếp', 'fill-answer': 'Điền đáp án', 'sequence-order': 'Sắp xếp trình tự', scenario: 'Câu hỏi tình huống',
};
const typeNames: Record<ExerciseQuestion['type'], string> = {
  'multiple-choice': 'Trắc nghiệm', 'true-false': 'Đúng / Sai', 'image-selection': 'Chọn vùng trên hình', matching: 'Nối / Ghép cặp', 'drag-and-drop': 'Kéo thả', 'fill-answer': 'Điền đáp án', 'sequence-order': 'Sắp xếp trình tự', scenario: 'Câu hỏi tình huống',
};
function isCorrect(q: ExerciseQuestion, a: ExerciseAnswer | undefined) {
  if (a === undefined) return false;
  if (Array.isArray(q.answer)) return Array.isArray(a) && q.answer.length === a.length && q.answer.every((v, i) => v === a[i]);
  if (q.type === 'fill-answer') return typeof a === 'string' && a.trim().toLocaleLowerCase('vi') === String(q.answer).trim().toLocaleLowerCase('vi');
  return a === q.answer;
}
function DeviceStrip() {
  return <div className="mb-4 grid grid-cols-4 items-end gap-3 rounded-[22px] bg-[#EAF2FF] px-4 py-3 sm:px-6">
    <div className="flex flex-col items-center"><span className="text-[48px] leading-none">🖱️</span><span className="mt-2 h-1.5 w-16 rounded-full bg-[#D0DFF4]" /></div>
    <div className="flex flex-col items-center"><span className="text-[48px] leading-none">⌨️</span><span className="mt-2 h-1.5 w-16 rounded-full bg-[#D0DFF4]" /></div>
    <div className="flex flex-col items-center"><span className="text-[48px] leading-none">🖥️</span><span className="mt-2 h-1.5 w-16 rounded-full bg-[#D0DFF4]" /></div>
    <div className="flex flex-col items-center"><span className="text-[48px] leading-none">🖨️</span><span className="mt-2 h-1.5 w-16 rounded-full bg-[#D0DFF4]" /></div>
  </div>;
}

export default function LessonExercise() {
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, ExerciseAnswer>>({});
  const [checked, setChecked] = useState<Record<string, boolean>>({});
  const [attempts, setAttempts] = useState<Record<string, number>>({});
  const [hintLevel, setHintLevel] = useState(0);
  const [showExplanation, setShowExplanation] = useState(false);
  const [finished, setFinished] = useState(false);
  const question = questions[index];
  const correct = checked[question.id] && isCorrect(question, answers[question.id]);
  const wrong = checked[question.id] && !isCorrect(question, answers[question.id]);
  const score = useMemo(() => questions.filter(q => isCorrect(q, answers[q.id])).length, [answers]);
  const updateAnswer = (answer: ExerciseAnswer) => { setAnswers(prev => ({ ...prev, [question.id]: answer })); setChecked(prev => ({ ...prev, [question.id]: false })); };
  const checkAnswer = () => { if (answers[question.id] === undefined || String(answers[question.id]).trim() === '') return; setChecked(prev => ({ ...prev, [question.id]: true })); setAttempts(prev => ({ ...prev, [question.id]: (prev[question.id] || 0) + 1 })); };
  const next = () => { if (index === questions.length - 1) setFinished(true); else setIndex(i => i + 1); setHintLevel(0); setShowExplanation(false); };
  const goBack = () => { window.location.href = '/lessons/computer-parts'; };
  const hintText = hintLevel === 0 ? 'Hãy quan sát cả bốn thiết bị. Tí Bot sẽ gợi ý từng chút nếu em cần.' : hintLevel === 1 ? 'Em hãy nghĩ xem bộ phận nào giúp em nhìn thấy chữ và hình ảnh nhé.' : 'Thiết bị ra đưa thông tin từ máy tính đến người dùng. Em hãy chọn thiết bị hiển thị thông tin.';

  if (finished) return <main className="min-h-screen bg-[#F3F7FE] px-4 py-10 text-[#193456]"><div className="mx-auto max-w-2xl rounded-[28px] border border-[#D8E5FA] bg-white p-8 text-center shadow-sm sm:p-12"><div className="text-6xl">🏆</div><h1 className="mt-4 text-3xl font-extrabold">Em đã hoàn thành!</h1><p className="mt-2 text-[#5A7192]">Tí Bot rất vui vì em đã cố gắng làm bài.</p><div className="my-7 rounded-2xl bg-[#EAF2FF] p-6"><p className="font-bold text-blue-700">KẾT QUẢ CỦA EM</p><p className="mt-2 text-5xl font-extrabold">{score}/{questions.length}</p><p className="mt-1 text-[#5A7192]">Số câu trả lời đúng</p></div><div className="flex flex-col justify-center gap-3 sm:flex-row"><button onClick={() => { setIndex(0); setAnswers({}); setChecked({}); setAttempts({}); setFinished(false); }} className="rounded-2xl bg-[#2463E9] px-6 py-3 font-bold text-white">Làm lại bài</button><button onClick={goBack} className="rounded-2xl border border-[#D8E5FA] px-6 py-3 font-bold text-[#2463E9]">Về bài học</button></div></div></main>;

  return <div className="min-h-screen bg-[#F3F7FE] text-[#193456]">
    <main className="mx-auto max-w-[1440px] px-4 pb-6 pt-6 sm:px-8 lg:px-12">
      <div className="mb-5 flex flex-wrap items-center gap-5"><button onClick={goBack} className="rounded-2xl border border-[#D8E5FA] bg-white px-5 py-4 font-bold text-[#2463E9]">← &nbsp; Quay lại</button><div className="min-w-0 flex-1"><h1 className="text-[25px] font-extrabold leading-tight sm:text-[28px]">{question.type === 'drag-and-drop' || question.type === 'sequence-order' ? 'Thư mục và tệp' : 'Các bộ phận của máy tính'}</h1><p className="mt-1 font-semibold text-[#5A7192]">Làm bài tập • Cùng Tí Bot khám phá</p></div><div className="w-full sm:ml-auto sm:w-[260px]"><div className="mb-2 flex justify-between font-extrabold text-[#2463E9]"><span>Câu {index + 1}/{questions.length}</span><span className="hidden sm:inline">{Math.round(((index + 1) / questions.length) * 100)}%</span></div><div className="h-[10px] overflow-hidden rounded-full bg-[#E2EAF6]"><div className="h-full rounded-full bg-[#2864E8] transition-all" style={{ width: `${((index + 1) / questions.length) * 100}%` }} /></div></div></div>
      <div className="grid items-stretch gap-6 lg:grid-cols-[1.55fr_1.05fr]">
        <section className="flex min-h-[600px] flex-col rounded-[24px] border border-[#D8E5FA] bg-white p-5 shadow-[0_5px_16px_rgba(38,78,130,0.06)] sm:p-6">
          <div className="mb-3 flex items-center justify-between gap-3"><span className="font-extrabold text-[#2463E9]">{labels[question.type]}</span><button onClick={() => { if ('speechSynthesis' in window) { window.speechSynthesis.cancel(); window.speechSynthesis.speak(new SpeechSynthesisUtterance(question.title)); } }} className="rounded-2xl border border-[#D8E5FA] px-4 py-3 font-bold text-[#2463E9]">♬ &nbsp; Đọc to</button></div>
          <h2 className="mb-4 text-[25px] font-extrabold leading-snug sm:text-[29px]">{question.title}</h2>
          {(question.type === 'multiple-choice' || question.type === 'image-selection') && <DeviceStrip />}
          {question.type === 'drag-and-drop' && <div className="mb-4 rounded-2xl bg-[#FFF4D9] px-4 py-3 text-sm font-semibold text-[#193456]">☝️ &nbsp; Giữ tay nắm ⋮⋮ và kéo thẻ. Thả vào vị trí em muốn, từ trên xuống dưới.</div>}
          <div className="flex-1"><ExerciseQuestionRenderer question={question} value={answers[question.id]} onChange={updateAnswer} disabled={!!checked[question.id]} /></div>
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-transparent pt-1"><div className={`text-sm font-semibold ${correct ? 'text-emerald-700' : wrong ? 'text-[#D9482B]' : 'text-[#5A7192]'}`}>{correct ? '✧ Giỏi quá! Em nhận thêm 1 sao.' : wrong ? `ⓧ Sai lần ${attempts[question.id] || 1} • ${attempts[question.id] >= 3 ? 'Được hướng dẫn, không cộng sao.' : 'Em thử lại nhé.'}` : question.type === 'drag-and-drop' || question.type === 'sequence-order' ? 'Đang sắp xếp • Chưa kiểm tra' : '♧ Chọn một đáp án rồi bấm Kiểm tra.'}</div><div className="flex gap-2">{wrong && attempts[question.id] < 3 && <button onClick={() => { setChecked(prev => ({ ...prev, [question.id]: false })); }} className="rounded-2xl bg-[#2864E8] px-5 py-3 font-bold text-white">↻ &nbsp; Thử lại</button>}{(correct || (wrong && attempts[question.id] >= 3)) ? <button onClick={() => { if (wrong) setShowExplanation(true); next(); }} className="rounded-2xl bg-[#2864E8] px-5 py-3 font-bold text-white">{index === questions.length - 1 ? 'Xem kết quả' : '→  Câu tiếp'}</button> : <button onClick={checkAnswer} disabled={answers[question.id] === undefined || String(answers[question.id]).trim() === ''} className="rounded-2xl bg-[#2864E8] px-5 py-3 font-bold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50">✓ &nbsp; Kiểm tra</button>}</div></div>
        </section>
        <aside className="flex min-h-[600px] flex-col rounded-[24px] border border-[#D8E5FA] bg-white p-5 shadow-[0_5px_16px_rgba(38,78,130,0.06)] sm:p-6">
          <div className="mb-5 flex items-center gap-4"><div className="relative flex h-[72px] w-[72px] items-center justify-center text-[48px]">🤖<span className="absolute -bottom-1 h-2 w-8 rounded-full bg-[#8CCBFF]" /></div><div><h2 className="text-[23px] font-extrabold">Tí Bot đồng hành</h2><p className="font-bold text-[#21875A]">● Cùng em học từng bước</p></div></div>
          <div className={`rounded-[22px] p-5 ${correct ? 'bg-[#E7F6ED]' : 'bg-[#EAF2FF]'}`}><h3 className={`mb-2 text-[19px] font-extrabold ${correct ? 'text-[#21875A]' : ''}`}>{correct ? 'Giỏi quá!' : wrong ? 'Chưa đúng rồi, mình thử lại nhé!' : hintLevel > 0 ? 'Tí Bot gợi ý cho em nhé!' : question.type === 'drag-and-drop' || question.type === 'sequence-order' ? 'Việc nào cần làm trước nhỉ?' : 'Minh ơi, em thử chọn một đáp án nhé!'}</h3><p className="leading-relaxed text-[#5A7192]">{correct ? question.explanation : wrong ? (attempts[question.id] >= 3 ? `Tí Bot cùng em hiểu từng bước. ${question.explanation}` : 'Em nhớ lại kiến thức đã học nhé. Em cứ thử lại, Tí Bot sẽ ở đây giúp em!') : hintText}</p></div>
          <div className="mt-4 mb-2 font-extrabold text-[#B96800]">♧ &nbsp; {correct ? 'Tí Bot chúc mừng em' : `Em đang ở mức ${Math.min(hintLevel + 1, 3)}/3`}</div>
          <div className="grid grid-cols-3 gap-2 text-center text-sm font-extrabold"><div className={`rounded-xl px-2 py-3 ${hintLevel === 0 ? 'bg-[#FFF4D9] text-[#B96800]' : 'bg-[#F1F5FC] text-[#5A7192]'}`}>❶ Quan sát</div><div className={`rounded-xl px-2 py-3 ${hintLevel === 1 ? 'bg-[#FFF4D9] text-[#B96800]' : 'bg-[#F1F5FC] text-[#5A7192]'}`}>❷ Nghĩ thử</div><div className={`rounded-xl px-2 py-3 ${hintLevel >= 2 ? 'bg-[#FFF4D9] text-[#B96800]' : 'bg-[#F1F5FC] text-[#5A7192]'}`}>❸ Hiểu bài</div></div>
          <div className="mt-4 flex gap-2 text-sm font-semibold text-[#5A7192]"><span className="text-xl text-[#2463E9]">♡</span><span>{correct ? '+1 sao cho câu em tự làm đúng.' : wrong ? 'Mỗi lần thử là một lần học thêm.' : 'Không cần vội. Em cứ thử nhé!'}</span></div>
          {showExplanation && <p className="mt-3 rounded-xl bg-[#E7F6ED] p-3 text-sm text-[#21875A]">{question.explanation}</p>}
          <div className="mt-auto grid grid-cols-2 gap-3 pt-8"><button onClick={() => setHintLevel(level => Math.min(level + 1, 2))} className="rounded-2xl border border-[#F1DDAF] bg-[#FFF5DC] px-3 py-4 font-extrabold text-[#B96800]">♧ &nbsp; Gợi ý thêm</button><button onClick={() => { if ('speechSynthesis' in window) { window.speechSynthesis.cancel(); window.speechSynthesis.speak(new SpeechSynthesisUtterance(hintText)); } }} className="rounded-2xl border border-[#D8E5FA] px-3 py-4 font-extrabold text-[#2463E9]">♬ &nbsp; Nói lại nhé</button></div>
        </aside>
      </div>
      <footer className="py-4 text-center font-semibold text-[#5A7192]"><span className="text-2xl text-[#2463E9]">♡</span> &nbsp; Mỗi lần thử là một lần học thêm. Tí Bot luôn ở đây cùng em.</footer>
    </main>
  </div>;
}
