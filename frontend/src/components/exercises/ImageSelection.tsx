import type { ExerciseComponentProps } from './types';

const defaults = [
  { id: 'screen', label: 'Màn hình', emoji: '🖥️' },
  { id: 'case', label: 'Thân máy', emoji: '🗄️' },
  { id: 'keyboard', label: 'Bàn phím', emoji: '⌨️' },
  { id: 'mouse', label: 'Chuột', emoji: '🖱️' },
];

export default function ImageSelection({ question, value, onChange, disabled }: ExerciseComponentProps) {
  const items = question.imageOptions ?? defaults;
  return <div className="space-y-3">
    <div className="rounded-2xl bg-sky-50 p-5 text-center">
      <div className="text-6xl" aria-hidden="true">💻</div>
      <p className="mt-2 text-sm text-slate-600">Hình minh họa máy tính · Chọn bộ phận phù hợp bên dưới</p>
    </div>
    <div className="grid grid-cols-2 gap-3">
      {items.map((item) => <button key={item.id} type="button" disabled={disabled} onClick={() => onChange(item.id)}
        className={`rounded-2xl border-2 p-4 text-center transition ${value === item.id ? 'border-blue-500 bg-blue-50 ring-2 ring-blue-100' : 'border-slate-200 bg-white hover:border-blue-300'} disabled:cursor-not-allowed`}>
        {item.emoji.startsWith('http') || item.emoji.startsWith('/')
          ? <img src={item.emoji} alt={item.label} className="mx-auto h-20 w-full object-contain" />
          : <span className="block h-20 text-4xl leading-[5rem]" aria-hidden="true">{item.emoji || '🖼️'}</span>}
        <span className="mt-2 block font-semibold text-slate-800">{item.label}</span>
      </button>)}
    </div>
  </div>;
}
