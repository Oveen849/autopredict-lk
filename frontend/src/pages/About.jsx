import { Link } from 'react-router-dom'
import useModelInfo from '../hooks/useModelInfo'

// ---------------------------------------------------------------------------
// Fixed content. The model comparison numbers come from the Phase 4 training
// run (hidden test set of 1,264 adverts). If you retrain, update this table.
// ---------------------------------------------------------------------------
const PIPELINE = [
  {
    title: 'Collect',
    text: 'A public dataset of 9,788 Sri Lankan used-car adverts, collected from online marketplaces between December 2024 and February 2025.',
  },
  {
    title: 'Clean',
    text: 'Re-posted adverts, new cars, leased cars, very old cars and unrealistic prices were removed. Vehicle variants were grouped into model families.',
  },
  {
    title: 'Learn',
    text: 'Four algorithms were trained on 80% of the adverts. The model learns the logarithm of the price, so a mistake on a cheap car counts as much as the same percentage mistake on an expensive one.',
  },
  {
    title: 'Check',
    text: 'The remaining 20% of adverts were hidden during training and used only to measure accuracy. Five-fold cross-validation confirmed the result was not luck.',
  },
  {
    title: 'Guard',
    text: 'The website only accepts a year, engine size, fuel type or transmission that the model has seen in at least three real adverts for that vehicle.',
  },
]

const MODELS = [
  { name: 'Linear Regression', r2: 0.95, cv: 0.943, mae: 4.3, typical: 5.7 },
  { name: 'Decision Tree', r2: 0.946, cv: 0.944, mae: 4.18, typical: 4.5 },
  { name: 'Random Forest', r2: 0.967, cv: 0.964, mae: 3.03, typical: 3.5, selected: true },
  { name: 'Gradient Boosting', r2: 0.959, cv: 0.957, mae: 3.64, typical: 4.4 },
]

const TECHNOLOGIES = [
  { group: 'Machine learning', items: ['Python', 'pandas', 'NumPy', 'scikit-learn', 'Matplotlib', 'Joblib'] },
  { group: 'Backend', items: ['Flask', 'Flask-CORS', 'JSON REST API'] },
  { group: 'Frontend', items: ['React', 'Vite', 'Tailwind CSS', 'React Router', 'Recharts'] },
]

function ModelDetails() {
  const info = useModelInfo()
  if (!info) return null

  const cautious = info.evaluation.test_cars_without_twin_in_training

  const rows = [
    ['Algorithm', info.model_name],
    ['Trained on', info.trained_on],
    ['Training adverts', info.training_data.rows_used.toLocaleString('en-US')],
    ['Adverts collected', info.training_data.listing_period],
    ['Vehicles supported', `${info.training_data.model_families} models from ${info.supported_brands} brands`],
    ['Adverts used for testing', info.evaluation.test_rows.toLocaleString('en-US')],
    ['R\u00b2 score', cautious.R2.toFixed(3)],
    [
      'Average error',
      `${cautious.MAE.toFixed(2)} lakhs (about Rs. ${Math.round(cautious.MAE * 100000).toLocaleString('en-US')})`,
    ],
    ['Typical error', `${cautious['Typical % error'].toFixed(1)}%`],
  ]

  return (
    <section className="mx-auto max-w-3xl px-6 py-24">
      <h2 className="text-4xl font-semibold tracking-tight md:text-5xl">The model in use.</h2>
      <p className="mt-4 text-lg text-muted">
        These details are read live from the API. The accuracy figures are the cautious ones: they
        are measured only on test adverts that have no identical twin in the training data.
      </p>
      <dl className="mt-10 divide-y divide-line border-y border-line">
        {rows.map(([label, value]) => (
          <div key={label} className="flex flex-wrap justify-between gap-x-6 gap-y-1 py-4">
            <dt className="text-muted">{label}</dt>
            <dd className="font-medium">{value}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}

function Limitations() {
  const info = useModelInfo()
  if (!info) return null

  return (
    <section className="mx-auto max-w-3xl px-6 pb-24">
      <h2 className="text-4xl font-semibold tracking-tight md:text-5xl">Honest limits.</h2>
      <ul className="mt-8 list-disc space-y-3 pl-5 text-lg text-muted">
        {info.limitations.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
    </section>
  )
}

export default function About() {
  return (
    <div>
      {/* Introduction */}
      <section className="mx-auto max-w-3xl px-6 pb-20 pt-20 md:pt-28">
        <h1 className="text-5xl font-semibold leading-[1.05] tracking-[-0.03em] md:text-6xl">
          About AutoPredict LK.
        </h1>
        <p className="mt-6 text-xl leading-relaxed text-muted md:text-2xl md:leading-relaxed">
          AutoPredict LK estimates the second-hand price of a vehicle in Sri Lanka. It is a software
          engineering portfolio project, built end to end: the data, the machine learning model, the
          API and this website.
        </p>
        <p className="mt-6 text-xl leading-relaxed text-muted md:text-2xl md:leading-relaxed">
          The model was trained from scratch on real adverts. It does not call any third-party
          price-prediction service.
        </p>
      </section>

      {/* How it works */}
      <section className="bg-surface py-24">
        <div className="mx-auto max-w-3xl px-6">
          <h2 className="text-4xl font-semibold tracking-tight md:text-5xl">How it was built.</h2>
          <ol className="mt-12 space-y-10">
            {PIPELINE.map((step, index) => (
              <li key={step.title} className="flex gap-6">
                <span className="text-4xl font-semibold tracking-tight text-black/25">{index + 1}</span>
                <div>
                  <h3 className="text-2xl font-semibold tracking-tight">{step.title}</h3>
                  <p className="mt-2 leading-relaxed text-muted">{step.text}</p>
                </div>
              </li>
            ))}
          </ol>
          <p className="mt-12 border-t border-line pt-6 text-sm leading-relaxed text-muted">
            One data problem is worth knowing about. The dataset&apos;s mileage column turned out to be
            calculated from the vehicle&apos;s age (exactly 11,000 km for every year), so it carried no
            real information. Mileage was left out rather than letting the model learn from it.
          </p>
        </div>
      </section>

      {/* Model comparison */}
      <section className="mx-auto max-w-3xl px-6 py-24">
        <h2 className="text-4xl font-semibold tracking-tight md:text-5xl">Four models, one winner.</h2>
        <p className="mt-4 text-lg text-muted">
          Each model was tested on adverts it had never seen. The Random Forest was best on every
          measure, and its training score was close to its test score, so it was not just memorising.
        </p>

        <div className="mt-10 overflow-x-auto">
          <table className="w-full min-w-[34rem] text-left text-sm">
            <thead>
              <tr className="border-b border-ink text-muted">
                <th className="py-3 pr-4 font-medium">Model</th>
                <th className="py-3 pr-4 font-medium">R&sup2; test</th>
                <th className="py-3 pr-4 font-medium">R&sup2; cross-val.</th>
                <th className="py-3 pr-4 font-medium">Avg. error (lakhs)</th>
                <th className="py-3 font-medium">Typical error</th>
              </tr>
            </thead>
            <tbody>
              {MODELS.map((model) => (
                <tr
                  key={model.name}
                  className={`border-b border-line ${model.selected ? 'font-semibold' : 'text-muted'}`}
                >
                  <td className="py-4 pr-4">
                    {model.name}
                    {model.selected && (
                      <span className="ml-2 rounded-full bg-ink px-2 py-0.5 text-xs font-medium text-white">
                        Selected
                      </span>
                    )}
                  </td>
                  <td className="py-4 pr-4">{model.r2.toFixed(3)}</td>
                  <td className="py-4 pr-4">{model.cv.toFixed(3)}</td>
                  <td className="py-4 pr-4">{model.mae.toFixed(2)}</td>
                  <td className="py-4">{model.typical.toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-4 text-sm text-muted">
          R&sup2; closer to 1 is better. Errors are measured on 1,264 test adverts. 1 lakh = Rs. 100,000.
        </p>
      </section>

      <div className="bg-surface">
        <ModelDetails />
      </div>

      <Limitations />

      {/* Technologies */}
      <section className="bg-black py-24 text-white">
        <div className="mx-auto max-w-3xl px-6">
          <h2 className="text-4xl font-semibold tracking-tight md:text-5xl">Built with.</h2>
          <div className="mt-12 grid gap-10 sm:grid-cols-3">
            {TECHNOLOGIES.map((group) => (
              <div key={group.group}>
                <h3 className="text-sm font-medium text-[#a1a1a6]">{group.group}</h3>
                <ul className="mt-4 space-y-2 text-lg">
                  {group.items.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Data source */}
      <section className="mx-auto max-w-3xl px-6 py-20">
        <h2 className="text-2xl font-semibold tracking-tight">Data source</h2>
        <p className="mt-3 leading-relaxed text-muted">
          The model was trained on a public Kaggle dataset of Sri Lankan used-car adverts. The prices
          in it are asking prices from online adverts, not confirmed selling prices.
        </p>
        <Link to="/predict" className="btn-primary mt-10 text-base">
          Try the predictor
        </Link>
      </section>
    </div>
  )
}