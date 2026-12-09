import type { ExerciseComponentProps } from './types';

export default function MultipleChoice({ question, value, onChange, disabled }: ExerciseComponentProps) {
  const options = question.options ?? [];
  return (
    <div className="space-y-3" role="radiogroup" aria-label={question.title}>
      {options.map((option, index) => {
        const optionValue = question.optionIds?.[index] ?? option
        const selected = value === optionValue
        return (
          <button key={optionValue} type="button" disabled={disabled} role="radio" aria-checked={selected}
            onClick={() => onChange(optionValue)}
            className={`flex w-full items-center gap-3 rounded-2xl border-2 p-4 text-left transition ${selected ? 'border-blue-500 bg-blue-50 text-blue-900' : 'border-slate-200 bg-white hover:border-blue-300'} disabled:cursor-not-allowed`}>
            <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl font-bold ${selected ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-600'}`}>{String.fromCharCode(65 + index)}</span>
            <span className="font-medium">{option}</span>
            {selected && <span className="ml-auto text-blue-600" aria-hidden="true">✓</span>}
          </button>
        );
      })}
    </div>
  );
}
