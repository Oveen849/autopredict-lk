import useModelInfo from '../../hooks/useModelInfo'

export default function Stats() {
  const info = useModelInfo()
  if (!info) return null

  const typicalError = info.evaluation.test_cars_without_twin_in_training['Typical % error']

  const items = [
    {
      value: info.training_data.rows_used.toLocaleString('en-US'),
      label: 'real adverts learned from',
    },
    {
      value: `${info.supported_brands} brands`,
      label: `${info.training_data.model_families} vehicle models supported`,
    },
    {
      value: `~${typicalError.toFixed(1)}%`,
      label: 'typical error on adverts the model had not seen',
    },
  ]

  return (
    <section className="bg-surface py-16">
      <div className="mx-auto grid max-w-5xl gap-10 px-6 text-center sm:grid-cols-3 sm:gap-0 sm:divide-x sm:divide-line">
        {items.map((item) => (
          <div key={item.label} className="px-4">
            <p className="text-5xl font-semibold tracking-tight">{item.value}</p>
            <p className="mt-2 text-sm text-muted">{item.label}</p>
          </div>
        ))}
      </div>
    </section>
  )
}