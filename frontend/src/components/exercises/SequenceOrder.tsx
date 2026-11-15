import type { ExerciseComponentProps } from './types';

export default function SequenceOrder({ question, value, onChange, disabled }: ExerciseComponentProps) {
  const initial = question.itemIds ?? question.items ?? question.options ?? [];
  const labels = new Map((question.itemIds ?? []).map((id, index) => [id, question.items?.[index] ?? id]));
  const current = Array.isArray(value) && value.length ? value : initial;
  const shift = (index: number, delta: number) => {
    const target = index + delta; if (target < 0 || target >= current.length) return;
    const next = [...current]; [next[index], next[target]] = [next[target], next[index]]; onChange(next);
  };
  return <div className="space-y-3">
    <p className="text-sm text-slate-500">Hãy sắp xếp các bước theo đúng thứ tự.</p>
    {current.map((item, index) => <div key={`${item}-${index}`} className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white p-3">
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-blue-600 font-bold text-white">{index + 1}</span><span className="flex-1 font-medium text-slate-800">{labels.get(item) ?? item}</span>
      <div className="flex gap-1"><button type="button" disabled={disabled || index === 0} onClick={() => shift(index, -1)} className="rounded-lg px-3 py-2 text-blue-700 hover:bg-blue-50 disabled:opacity-30" aria-label="Lên">↑</button><button type="button" disabled={disabled || index === current.length - 1} onClick={() => shift(index, 1)} className="rounded-lg px-3 py-2 text-blue-700 hover:bg-blue-50 disabled:opacity-30" aria-label="Xuống">↓</button></div>
    </div>)}
  </div>;
}
