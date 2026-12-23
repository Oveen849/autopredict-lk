import { Link } from 'react-router-dom'

export default function NotFound() {
  return (
    <section className="mx-auto max-w-5xl px-6 py-32 text-center">
      <h1 className="text-7xl font-semibold tracking-tight">404</h1>
      <p className="mt-3 text-xl text-muted">That page does not exist.</p>
      <Link to="/" className="mt-8 inline-block font-medium underline underline-offset-4">
        Back to home
      </Link>
    </section>
  )
}