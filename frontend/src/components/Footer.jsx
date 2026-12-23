import useApiStatus from '../hooks/useApiStatus'

const STATUS = {
  checking: { text: 'Checking API\u2026', dot: 'bg-zinc-400' },
  online: { text: 'API online', dot: 'bg-emerald-500' },
  degraded: { text: 'API online, model not loaded', dot: 'bg-amber-500' },
  offline: { text: 'API offline', dot: 'bg-red-500' },
}

export default function Footer() {
  const status = STATUS[useApiStatus()]

  return (
    <footer className="border-t border-line bg-surface py-10">
      <div className="mx-auto max-w-5xl px-6 text-center text-xs text-muted">
        <p>
          <span className="font-semibold text-ink">AutoPredict LK</span> &middot; A machine learning
          portfolio project
        </p>
        <p className="mt-1">
          Prices are estimates based on online asking prices, not guaranteed selling prices.
        </p>
        <p className="mt-4 inline-flex items-center gap-2">
          <span className={`h-1.5 w-1.5 rounded-full ${status.dot}`} />
          {status.text}
        </p>
      </div>
    </footer>
  )
}