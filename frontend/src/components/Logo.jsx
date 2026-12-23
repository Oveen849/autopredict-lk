// The AutoPredict LK logo: a gauge in a rounded square.
// It uses the current text colour, so it works on any background.

export function LogoMark({ size = 28, className = '' }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      className={className}
      aria-hidden="true"
    >
      <rect width="32" height="32" rx="8" fill="currentColor" />
      <path
        d="M9.636 22.364A9 9 0 1 1 22.364 22.364"
        stroke="#ffffff"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
      <path d="M16 16 21 10.5" stroke="#ffffff" strokeWidth="2.2" strokeLinecap="round" />
      <circle cx="16" cy="16" r="1.8" fill="#ffffff" />
    </svg>
  )
}

export default function Logo({ size = 28 }) {
  return (
    <span className="inline-flex items-center gap-2.5">
      <LogoMark size={size} className="text-ink" />
      <span className="text-base font-semibold tracking-tight">AutoPredict LK</span>
    </span>
  )
}