import type { ExerciseComponentProps } from './types';

export default function TrueFalse({ question, value, onChange, disabled }: ExerciseComponentProps) {
  const options = [{ label: 'Đúng', value: question.backendBoolean ? 'true' : 'Đúng', icon: '✓', style: 'border-emerald-200 hover:border-emerald-400' }, { label: 'Sai', value: question.backendBoolean ? 'false' : 'Sai', icon: '✕', style: 'border-rose-200 hover:border-rose-400' }];
  return <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
    {options.map((option) => <button key={option.value} type="button" disabled={disabled} onClick={() => onChange(option.value)}
      className={`flex items-center justify-center gap-3 rounded-2xl border-2 p-5 font-bold transition disabled:cursor-not-allowed ${option.style} ${value === option.value ? (option.label === 'Đúng' ? 'bg-emerald-50 ring-2 ring-emerald-300' : 'bg-rose-50 ring-2 ring-rose-300') : 'bg-white'}`}>
      <span className="text-2xl">{option.icon}</span>{option.label}
    </button>)}
  </div>;
}
