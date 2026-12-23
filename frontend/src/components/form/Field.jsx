import { ChevronDown } from 'lucide-react'

const base =
  'w-full rounded-xl border bg-surface px-4 py-3.5 text-base text-ink outline-none transition placeholder:text-muted/70 focus:border-ink disabled:cursor-not-allowed disabled:opacity-50'

export const inputClass = (hasError) => `${base} ${hasError ? 'border-red-500' : 'border-transparent'}`

// A label, the input (children), and an error or hint message underneath
export function Field({ label, htmlFor, error, hint, children }) {
  return (
    <div>
      <label htmlFor={htmlFor} className="mb-2 block text-sm font-medium">
        {label}
      </label>
      {children}
      {error ? (
        <p className="mt-2 text-sm text-red-600">{error}</p>
      ) : hint ? (
        <p className="mt-2 text-sm text-muted">{hint}</p>
      ) : null}
    </div>
  )
}

// A dropdown with a custom arrow. options = [{ value, label }]
export function SelectInput({ id, value, onChange, options, placeholder, disabled, hasError }) {
  return (
    <div className="relative">
      <select
        id={id}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        disabled={disabled}
        className={`${inputClass(hasError)} appearance-none pr-10`}
      >
        <option value="">{placeholder}</option>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
      <ChevronDown
        size={18}
        className="pointer-events-none absolute right-4 top-1/2 -translate-y-1/2 text-muted"
      />
    </div>
  )
}