import type { ExerciseComponentProps } from './types';

export default function FillAnswer({ value, onChange, disabled }: ExerciseComponentProps) {
  return <div className="space-y-2">
    <label className="block text-sm font-semibold text-slate-700" htmlFor="fill-answer">Câu trả lời của em</label>
    <input id="fill-answer" value={typeof value === 'string' ? value : ''} disabled={disabled} onChange={(event) => onChange(event.target.value)}
      placeholder="Nhập đáp án vào đây..." className="w-full rounded-2xl border-2 border-slate-200 bg-white px-4 py-4 text-base outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:ring-4 focus:ring-blue-100 disabled:bg-slate-100" />
    <p className="text-xs text-slate-500">Em có thể viết câu trả lời ngắn gọn.</p>
  </div>;
}
