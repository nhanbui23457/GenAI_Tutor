import type { ExerciseComponentProps } from './types';

export default function Matching({ question, value, onChange, disabled }: ExerciseComponentProps) {
  const pairs = question.pairs ?? [];
  const answers = Array.isArray(value) ? value : [];
  const update = (index: number, next: string) => {
    const result = [...answers]; result[index] = next; onChange(result);
  };
  const leftItems = question.matchItems?.leftItems ?? pairs.map((pair) => ({ id: pair.left, text: pair.left }));
  const rightItems = question.matchItems?.rightItems ?? pairs.map((pair) => ({ id: pair.right, text: pair.right }));
  return <div className="space-y-3">
    {leftItems.map((item, index) => <div key={item.id} className="grid grid-cols-1 items-center gap-2 rounded-2xl border border-slate-200 bg-white p-3 sm:grid-cols-[1fr_auto_1fr]">
      <div className="rounded-xl bg-blue-50 px-3 py-3 font-semibold text-blue-900">{item.text}</div>
      <span className="hidden text-slate-400 sm:block" aria-hidden="true">↔</span>
      <select value={answers[index] ?? ''} disabled={disabled} onChange={(event) => update(index, event.target.value)}
        className="min-w-0 rounded-xl border border-slate-200 bg-white px-3 py-3 text-slate-700 outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100">
        <option value="">Chọn cặp phù hợp...</option>
        {rightItems.map((option) => <option key={option.id} value={question.matchItems ? option.id : option.text}>{option.text}</option>)}
      </select>
    </div>)}
  </div>;
}
