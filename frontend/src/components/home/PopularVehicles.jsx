import { ChevronRight } from 'lucide-react'
import { Link } from 'react-router-dom'

// Only vehicles that exist in the training data
const VEHICLES = [
  { brand: 'TOYOTA', model: 'AQUA', name: 'Toyota Aqua', type: 'Hybrid hatchback' },
  { brand: 'TOYOTA', model: 'PRIUS', name: 'Toyota Prius', type: 'Hybrid' },
  { brand: 'TOYOTA', model: 'VITZ', name: 'Toyota Vitz', type: 'Compact hatchback' },
  { brand: 'TOYOTA', model: 'AXIO', name: 'Toyota Axio', type: 'Compact sedan' },
  { brand: 'TOYOTA', model: 'PREMIO', name: 'Toyota Premio', type: 'Mid-size sedan' },
  { brand: 'SUZUKI', model: 'WAGON R', name: 'Suzuki Wagon R', type: 'Mini car' },
  { brand: 'SUZUKI', model: 'ALTO', name: 'Suzuki Alto', type: 'Mini hatchback' },
  { brand: 'HONDA', model: 'FIT', name: 'Honda Fit', type: 'Compact hatchback' },
  { brand: 'NISSAN', model: 'LEAF', name: 'Nissan Leaf', type: 'Electric' },
]

export default function PopularVehicles() {
  return (
    <section className="mx-auto max-w-5xl px-6 py-24">
      <div className="mb-12 text-center">
        <h2 className="text-4xl font-semibold tracking-tight md:text-5xl">Popular vehicles.</h2>
        <p className="mt-4 text-xl text-muted">
          Choose one to start a prediction with it already selected.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {VEHICLES.map((vehicle) => {
          const query = new URLSearchParams({ brand: vehicle.brand, model: vehicle.model })
          return (
            <Link
              key={vehicle.name}
              to={`/predict?${query.toString()}`}
              className="card group flex flex-col justify-between p-7 transition-transform duration-300 hover:scale-[1.02]"
            >
              <div>
                <p className="text-xl font-semibold tracking-tight">{vehicle.name}</p>
                <p className="mt-1 text-muted">{vehicle.type}</p>
              </div>
              <p className="mt-10 inline-flex items-center gap-1 text-sm font-medium">
                Estimate price
                <ChevronRight size={16} className="transition-transform group-hover:translate-x-0.5" />
              </p>
            </Link>
          )
        })}
      </div>
    </section>
  )
}