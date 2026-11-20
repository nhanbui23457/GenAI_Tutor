import { useState } from 'react';
import type { ExerciseComponentProps } from './types';

export default function DragAndDrop({ question, value, onChange, disabled }: ExerciseComponentProps) {
  const items = question.itemIds ?? question.items ?? question.options ?? [];
  const labels = new Map((question.itemIds ?? []).map((id, index) => [id, question.items?.[index] ?? id]));
  const current = Array.isArray(value) && value.length ? value : items;
  const [dragged, setDragged] = useState<string | null>(null);
  const moveItem = (target: string) => {
    if (!dragged || dragged === target) return;
    const next = [...current]; const from = next.indexOf(dragged); const to = next.indexOf(target);
    if (from < 0 || to < 0) return;
    next.splice(from, 1); next.splice(to, 0, dragged); onChange(next); setDragged(null);
  };
  return <div className="space-y-3">
    <p className="text-sm text-slate-500">Kéo các thẻ để sắp xếp, hoặc dùng nút mũi tên để di chuyển.</p>
    {current.map((item, index) => <div key={`${item}-${index}`} draggable={!disabled} onDragStart={() => setDragged(item)} onDragOver={(event) => event.preventDefault()} onDrop={() => moveItem(item)} onDragEnd={() => setDragged(null)}
      className={`flex items-center gap-3 rounded-2xl border-2 border-slate-200 bg-white p-3 ${dragged === item ? 'opacity-50' : ''}`}>
      <span className="cursor-grab text-xl text-slate-400" aria-hidden="true">⠿</span><span className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-50 font-bold text-blue-700">{index + 1}</span>
      <span className="flex-1 font-medium text-slate-800">{labels.get(item) ?? item}</span>
      <button type="button" disabled={disabled || index === 0} onClick={() => { const next = [...current]; [next[index - 1], next[index]] = [next[index], next[index - 1]]; onChange(next); }} className="rounded-lg px-2 py-1 text-lg text-blue-700 hover:bg-blue-50 disabled:opacity-30" aria-label="Di chuyển lên">↑</button>
      <button type="button" disabled={disabled || index === current.length - 1} onClick={() => { const next = [...current]; [next[index + 1], next[index]] = [next[index], next[index + 1]]; onChange(next); }} className="rounded-lg px-2 py-1 text-lg text-blue-700 hover:bg-blue-50 disabled:opacity-30" aria-label="Di chuyển xuống">↓</button>
    </div>)}
  </div>;
}
