import type { ExerciseComponentProps } from './types';

export default function ScenarioQuestion({ question, value, onChange, disabled }: ExerciseComponentProps) {
  return <div className="space-y-4">
    <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4">
      <div className="mb-2 flex items-center gap-2 font-bold text-amber-900"><span aria-hidden="true">💡</span> Tình huống</div>
      <p className="leading-7 text-slate-700">{question.scenario ?? question.instruction ?? question.title}</p>
    </div>
    {(question.options?.length ?? 0) > 0 ? <div className="space-y-3">
      {question.options!.map((option, index) => {
        const optionValue = question.optionIds?.[index] ?? option
        return <button key={optionValue} type="button" disabled={disabled} onClick={() => onChange(optionValue)} className={`flex w-full items-center gap-3 rounded-2xl border-2 p-4 text-left transition ${value === optionValue ? 'border-blue-500 bg-blue-50' : 'border-slate-200 bg-white hover:border-blue-300'} disabled:cursor-not-allowed`}>
        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-slate-100 font-bold text-slate-600">{String.fromCharCode(65 + index)}</span><span className="font-medium text-slate-800">{option}</span>
      </button>
      })}
    </div> : <textarea value={typeof value === 'string' ? value : ''} disabled={disabled} onChange={(event) => onChange(event.target.value)} rows={4} placeholder="Em sẽ xử lý tình huống này như thế nào?" className="w-full rounded-2xl border-2 border-slate-200 p-4 outline-none focus:border-blue-500 focus:ring-4 focus:ring-blue-100 disabled:bg-slate-100" />}
  </div>;
}
