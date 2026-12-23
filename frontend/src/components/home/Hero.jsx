import { ChevronRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { LogoMark } from '../Logo'

export default function Hero() {
  return (
    <section className="mx-auto max-w-5xl px-6 pb-24 pt-20 text-center md:pt-28">
      <LogoMark size={64} className="mx-auto text-ink" />

      <h1 className="mx-auto mt-8 max-w-4xl text-5xl font-semibold leading-[1.05] tracking-[-0.03em] md:text-7xl">
        Know Your Vehicle&apos;s Real Value.
      </h1>

      <p className="mx-auto mt-6 max-w-2xl text-xl text-muted md:text-2xl md:leading-snug">
        Enter a few details about a second-hand car and get an estimated price in Sri Lankan
        Rupees, from a model trained on thousands of real Sri Lankan vehicle adverts.
      </p>

      <div className="mt-10 flex flex-wrap items-center justify-center gap-x-8 gap-y-4">
        <Link to="/predict" className="btn-primary text-base">
          Predict Vehicle Price
        </Link>
        <a
          href="#how-it-works"
          className="inline-flex items-center gap-1 text-base font-medium text-ink hover:underline"
        >
          How it works
          <ChevronRight size={18} />
        </a>
      </div>

      <p className="mt-10 text-sm text-muted">
        Estimates are based on asking prices from adverts between December 2024 and February 2025.
      </p>
    </section>
  )
}