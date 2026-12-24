import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import useAnalytics from '../hooks/useAnalytics'
import { formatLakhs, formatLKR, pretty } from '../utils/format'

const INK = '#1d1d1f'
const GRID = '#e5e5ea'
const AXIS = { fontSize: 12, fill: '#6e6e73' }
const TOOLTIP = {
  cursor: { fill: 'rgba(0, 0, 0, 0.04)' },
  contentStyle: {
    borderRadius: 12,
    border: '1px solid #d2d2d7',
    boxShadow: 'none',
    fontSize: 13,
  },
}

function ChartCard({ title, caption, className = '', children }) {
  return (
    <div className={`card p-6 md:p-8 ${className}`}>
      <h2 className="text-2xl font-semibold tracking-tight">{title}</h2>
      {caption && <p className="mt-1 text-sm text-muted">{caption}</p>}
      <div className="mt-6 h-72">{children}</div>
    </div>
  )
}

function Stat({ label, value, note }) {
  return (
    <div className="card p-6 md:p-8">
      <p className="text-sm text-muted">{label}</p>
      <p className="mt-2 text-4xl font-semibold tracking-tight">{value}</p>
      {note && <p className="mt-1 text-sm text-muted">{note}</p>}
    </div>
  )
}

export default function Dashboard() {
  const { data, error, loading } = useAnalytics()

  let body
  if (loading) {
    body = <p className="mt-16 text-center text-muted">Loading analytics&hellip;</p>
  } else if (error) {
    body = (
      <div className="mt-12 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        <p className="font-medium">{error.message}</p>
        <button type="button" className="mt-2 underline" onClick={() => window.location.reload()}>
          Try again
        </button>
      </div>
    )
  } else if (data.total_predictions === 0) {
    body = (
      <div className="card mt-12 p-10 text-center">
        <h2 className="text-2xl font-semibold tracking-tight">No predictions yet.</h2>
        <p className="mt-2 text-muted">
          This page fills up as predictions are made. Make the first one now.
        </p>
        <Link to="/predict" className="btn-primary mt-8 text-base">
          Predict vehicle price
        </Link>
      </div>
    )
  } else {
    const brandData = data.popular_brands.map((item) => ({ ...item, name: pretty(item.name) }))
    const yearData = data.year_distribution.map((item) => ({ ...item, year: String(item.year) }))
    const topBrand = brandData[0]

    body = (
      <div className="mt-12 space-y-6">
        <div className="grid gap-6 md:grid-cols-3">
          <Stat label="Total predictions" value={data.total_predictions.toLocaleString('en-US')} />
          <Stat
            label="Average predicted price"
            value={formatLKR(data.average_price)}
            note={`About ${formatLakhs(data.average_price)}`}
          />
          <Stat
            label="Most predicted brand"
            value={topBrand.name}
            note={`${topBrand.count} prediction${topBrand.count === 1 ? '' : 's'}`}
          />
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          <ChartCard title="Popular brands" caption="Number of predictions per brand">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={brandData} layout="vertical" margin={{ left: 8, right: 16 }}>
                <CartesianGrid horizontal={false} stroke={GRID} />
                <XAxis type="number" allowDecimals={false} tick={AXIS} axisLine={false} tickLine={false} />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={96}
                  tick={AXIS}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip {...TOOLTIP} formatter={(value) => [value, 'Predictions']} />
                <Bar dataKey="count" fill={INK} radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard
            title="Price distribution"
            caption="Predicted price in Sri Lankan rupees (M = million)"
          >
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.price_distribution} margin={{ left: -16, right: 8 }}>
                <CartesianGrid vertical={false} stroke={GRID} />
                <XAxis dataKey="label" interval={0} tick={AXIS} axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} tick={AXIS} axisLine={false} tickLine={false} />
                <Tooltip {...TOOLTIP} formatter={(value) => [value, 'Predictions']} />
                <Bar dataKey="count" fill={INK} radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>
        </div>

        <ChartCard title="Vehicle year distribution" caption="Manufacturing year of the vehicles people asked about">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={yearData} margin={{ left: -16, right: 8 }}>
              <CartesianGrid vertical={false} stroke={GRID} />
              <XAxis dataKey="year" tick={AXIS} axisLine={false} tickLine={false} />
              <YAxis allowDecimals={false} tick={AXIS} axisLine={false} tickLine={false} />
              <Tooltip {...TOOLTIP} formatter={(value) => [value, 'Predictions']} />
              <Bar dataKey="count" fill={INK} radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        <p className="pt-4 text-center text-sm text-muted">
          These charts show the vehicles people asked about on this website. They are not a picture
          of the whole Sri Lankan car market.
        </p>
      </div>
    )
  }

  return (
    <section className="mx-auto max-w-5xl px-6 pb-24 pt-16 md:pt-24">
      <h1 className="text-center text-5xl font-semibold tracking-[-0.03em]">Analytics.</h1>
      <p className="mt-3 text-center text-xl text-muted">
        What people are asking AutoPredict LK about.
      </p>
      {body}
    </section>
  )
}