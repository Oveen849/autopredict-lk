import { Link, useLocation } from 'react-router-dom'
import useModelInfo from '../hooks/useModelInfo'
import { formatLakhs, formatLKR, pretty } from '../utils/format'

const FALLBACK_LIMITATIONS = [
  'The model does not know the vehicle\u2019s condition, mileage or options.',
  'It learned from asking prices in adverts, not confirmed selling prices.',
  'The adverts are from December 2024 to February 2025, so the market may have changed.',
]

export default function Results() {
  const { state } = useLocation()
  const info = useModelInfo()
  const result = state?.result

  if (!result) {
    return (
      <section className="mx-auto max-w-5xl px-6 py-32 text-center">
        <h1 className="text-5xl font-semibold tracking-tight">No prediction yet.</h1>
        <p className="mt-3 text-xl text-muted">Enter a vehicle&apos;s details to get an estimate.</p>
        <Link to="/predict" className="btn-primary mt-10 text-base">
          Predict vehicle price
        </Link>
      </section>
    )
  }

  const family = state.family
  const vehicle = result.vehicle
  const typicalError = info?.evaluation?.test_cars_without_twin_in_training?.['Typical % error']
  const limitations = info?.limitations ?? FALLBACK_LIMITATIONS

  const details = [
    ['Brand', pretty(vehicle.brand)],
    ['Model', pretty(vehicle.model)],
    ['Year', vehicle.year],
    ['Engine', `${Number(vehicle.engine_cc).toLocaleString('en-US')} cc`],
    ['Fuel type', pretty(vehicle.fuel_type)],
    ['Transmission', pretty(vehicle.transmission)],
  ]

  const explanation = [
    family &&
      `The model compared this vehicle with ${family.ads} adverts for the ${pretty(vehicle.brand)} ${pretty(vehicle.model)} in its training data. ${
        family.reliability === 'good' ? 'That is a good amount of data.' : 'That is a limited amount of data.'
      }`,
    'It looks at the vehicle\u2019s age, engine size, fuel type, transmission, brand and model.',
    typicalError &&
      `On adverts it had never seen, the typical difference between its estimate and the asking price was about ${typicalError.toFixed(1)}%. Some estimates are closer and some are further away.`,
  ].filter(Boolean)

  return (
    <div>
      <section className="mx-auto max-w-5xl px-6 pb-16 pt-20 text-center md:pt-28">
        <p className="text-lg font-semibold text-muted">Estimated price</p>
        <h1 className="mt-2 text-6xl font-semibold tracking-[-0.03em] md:text-8xl">
          {formatLKR(result.predicted_price)}
        </h1>
        <p className="mt-4 text-xl text-muted">
          About {formatLakhs(result.predicted_price)} &middot; {result.message}
        </p>
      </section>

      <section className="mx-auto max-w-3xl space-y-6 px-6 pb-24">
        <div className="card p-8">
          <h2 className="text-2xl font-semibold tracking-tight">Vehicle</h2>
          <dl className="mt-6 grid grid-cols-2 gap-x-6 gap-y-5 sm:grid-cols-3">
            {details.map(([label, value]) => (
              <div key={label}>
                <dt className="text-sm text-muted">{label}</dt>
                <dd className="mt-1 text-lg font-medium">{value}</dd>
              </div>
            ))}
          </dl>
        </div>

        {result.warnings.length > 0 && (
          <div className="card border border-ink p-8">
            <h2 className="text-2xl font-semibold tracking-tight">Please note</h2>
            <ul className="mt-4 list-disc space-y-2 pl-5 text-muted">
              {result.warnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          </div>
        )}

        <div className="card p-8">
          <h2 className="text-2xl font-semibold tracking-tight">How this estimate was made</h2>
          <ul className="mt-4 list-disc space-y-2 pl-5 text-muted">
            {explanation.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </div>

        <div className="card p-8">
          <h2 className="text-2xl font-semibold tracking-tight">What this estimate does not know</h2>
          <ul className="mt-4 list-disc space-y-2 pl-5 text-muted">
            {limitations.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
          <p className="mt-6 text-sm text-muted">{result.note}</p>
        </div>

        <div className="flex flex-wrap items-center justify-center gap-x-8 gap-y-4 pt-6">
          <Link to="/predict" className="btn-primary text-base">
            Make another prediction
          </Link>
          <Link
            to={`/predict?brand=${encodeURIComponent(vehicle.brand)}&model=${encodeURIComponent(vehicle.model)}`}
            className="text-base font-medium hover:underline"
          >
            Change these details
          </Link>
        </div>
      </section>
    </div>
  )
}