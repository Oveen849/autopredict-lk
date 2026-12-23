const STEPS = [
  {
    number: '1',
    title: 'Enter the details.',
    text: 'Choose the brand, model, year, fuel type, transmission and engine size of the vehicle.',
  },
  {
    number: '2',
    title: 'The model analyses it.',
    text: 'A Random Forest model trained on real Sri Lankan adverts compares your vehicle with similar ones.',
  },
  {
    number: '3',
    title: 'Get your estimate.',
    text: 'See an estimated price in LKR, together with warnings when the data behind it is thin.',
  },
]

export default function HowItWorks() {
  return (
    <section id="how-it-works" className="scroll-mt-12 bg-black py-24 text-white">
      <div className="mx-auto max-w-5xl px-6">
        <h2 className="text-center text-4xl font-semibold tracking-tight md:text-5xl">
          How it works.
        </h2>

        <div className="mt-16 grid gap-12 md:grid-cols-3">
          {STEPS.map((step) => (
            <div key={step.number}>
              <p className="text-7xl font-semibold tracking-tight text-white/30">{step.number}</p>
              <h3 className="mt-4 text-2xl font-semibold tracking-tight">{step.title}</h3>
              <p className="mt-3 leading-relaxed text-[#a1a1a6]">{step.text}</p>
            </div>
          ))}
        </div>

        <p className="mx-auto mt-20 max-w-2xl border-t border-white/15 pt-8 text-center text-sm leading-relaxed text-[#a1a1a6]">
          <span className="font-semibold text-white">An estimate, not a guarantee.</span> The model
          learned from asking prices in online adverts, and it does not know a vehicle&apos;s
          condition, mileage or options. Treat the result as a starting point for your own research.
        </p>
      </div>
    </section>
  )
}