interface LoadingStateProps {
  message?: string;
}

export function LoadingState({ message = 'Loading reconciliation data...' }: LoadingStateProps) {
  return (
    <div className="space-y-6" role="status" aria-live="polite" aria-label={message}>
      <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-6">
        {Array.from({ length: 6 }).map((_, idx) => (
          <div
            key={idx}
            className="rounded-lg border border-slate-200 bg-white p-4"
          >
            <div className="h-3 w-24 rounded bg-slate-200" />
            <div className="mt-3 h-7 w-16 rounded bg-slate-200" />
          </div>
        ))}
      </div>
      <div className="rounded-lg border border-slate-200 bg-white p-6">
        <div className="mb-4 h-4 w-48 rounded bg-slate-200" />
        <div className="space-y-3">
          {Array.from({ length: 6 }).map((_, idx) => (
            <div key={idx} className="h-10 w-full rounded bg-slate-100" />
          ))}
        </div>
        <p className="mt-4 text-xs text-slate-500">{message}</p>
      </div>
    </div>
  );
}
