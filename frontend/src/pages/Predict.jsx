import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Field, SelectInput, inputClass } from '../components/form/Field'
import { getBrands, getModels, predictPrice } from '../services/api'
import { pretty } from '../utils/format'

const EMPTY_FORM = {
  brand: '',
  model: '',
  year: '',
  engine_cc: '',
  transmission: '',
  fuel_type: '',
}

// Checks done in the browser before anything is sent. The server checks again.
function validate(form) {
  const found = {}
  if (!form.brand) found.brand = 'Choose a brand.'
  if (!form.model) found.model = 'Choose a model.'
  if (!form.year) found.year = 'Choose the manufacturing year.'
  if (!form.engine_cc) {
    found.engine_cc = 'Enter the engine capacity in cc.'
  } else {
    const cc = Number(form.engine_cc)
    if (!Number.isFinite(cc) || cc < 500 || cc > 4500) {
      found.engine_cc = 'Enter a size between 500 and 4500 cc.'
    }
  }
  if (!form.fuel_type) found.fuel_type = 'Choose the fuel type.'
  if (!form.transmission) found.transmission = 'Choose the transmission.'
  return found
}

export default function Predict() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()

  const [brands, setBrands] = useState([])
  const [models, setModels] = useState([])
  const [form, setForm] = useState(EMPTY_FORM)
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState(null)
  const [pageState, setPageState] = useState('loading') // loading | ready | error
  const [modelsLoading, setModelsLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const requestId = useRef(0) // ignores slow answers from an older brand choice

  const selectedModel = useMemo(
    () => models.find((item) => item.name === form.model) || null,
    [models, form.model],
  )

  function chooseModel(name, list) {
    const found = list.find((item) => item.name === name)
    setForm((current) => ({
      ...current,
      model: name,
      year: '',
      engine_cc: '',
      // When there is only one possible value, choose it for the user
      transmission: found && found.transmissions.length === 1 ? found.transmissions[0] : '',
      fuel_type: found && found.fuel_types.length === 1 ? found.fuel_types[0] : '',
    }))
    setErrors({})
  }

  async function chooseBrand(brand, preferredModel = '') {
    const id = ++requestId.current
    setForm({ ...EMPTY_FORM, brand })
    setModels([])
    setErrors({})
    setServerError(null)
    if (!brand) return

    setModelsLoading(true)
    try {
      const data = await getModels(brand)
      if (id !== requestId.current) return
      setModels(data.models)
      if (preferredModel && data.models.some((item) => item.name === preferredModel)) {
        chooseModel(preferredModel, data.models)
      }
    } catch (error) {
      if (id === requestId.current) setServerError(error)
    } finally {
      if (id === requestId.current) setModelsLoading(false)
    }
  }

  // Load the brand list once. If the page was opened from a popular-vehicle card,
  // the brand and model come from the address (?brand=TOYOTA&model=AQUA).
  useEffect(() => {
    let cancelled = false
    getBrands()
      .then((data) => {
        if (cancelled) return
        setBrands(data.brands)
        setPageState('ready')
        const brand = (searchParams.get('brand') || '').toUpperCase()
        const model = (searchParams.get('model') || '').toUpperCase()
        if (data.brands.includes(brand)) chooseBrand(brand, model)
      })
      .catch((error) => {
        if (cancelled) return
        setServerError(error)
        setPageState('error')
      })
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function setField(name, value) {
    setForm((current) => ({ ...current, [name]: value }))
    setErrors((current) => ({ ...current, [name]: undefined }))
    setServerError(null)
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const found = validate(form)
    setErrors(found)
    if (Object.keys(found).length > 0) return

    setSubmitting(true)
    setServerError(null)
    try {
      const result = await predictPrice({
        brand: form.brand,
        model: form.model,
        year: Number(form.year),
        engine_cc: Number(form.engine_cc),
        transmission: form.transmission,
        fuel_type: form.fuel_type,
      })
      navigate('/results', { state: { result, family: selectedModel } })
    } catch (error) {
      setServerError(error)
    } finally {
      setSubmitting(false)
    }
  }

  const yearOptions = selectedModel
    ? Array.from(
        { length: selectedModel.year_max - selectedModel.year_min + 1 },
        (_, index) => selectedModel.year_max - index,
      )
        .filter((year) => !selectedModel.supported_years || selectedModel.supported_years.includes(year))
        .map((year) => ({ value: String(year), label: String(year) }))
    : []

  return (
    <section className="mx-auto max-w-xl px-6 pb-24 pt-16 md:pt-24">
      <h1 className="text-center text-5xl font-semibold tracking-[-0.03em]">
        Predict vehicle price.
      </h1>
      <p className="mt-3 text-center text-xl text-muted">
        Tell us about the vehicle. We will estimate what it is worth.
      </p>

      {pageState === 'loading' && <p className="mt-16 text-center text-muted">Loading vehicles&hellip;</p>}

      {pageState === 'error' && (
        <div className="mt-12 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          <p className="font-medium">{serverError?.message}</p>
          <button type="button" className="mt-2 underline" onClick={() => window.location.reload()}>
            Try again
          </button>
        </div>
      )}

      {pageState === 'ready' && (
        <form noValidate onSubmit={handleSubmit} className="mt-12 space-y-6">
          <Field label="Brand" htmlFor="brand" error={errors.brand}>
            <SelectInput
              id="brand"
              value={form.brand}
              onChange={(value) => chooseBrand(value)}
              options={brands.map((brand) => ({ value: brand, label: pretty(brand) }))}
              placeholder="Choose a brand"
              hasError={Boolean(errors.brand)}
            />
          </Field>

          <Field
            label="Model"
            htmlFor="model"
            error={errors.model}
            hint={
              selectedModel?.reliability === 'limited'
                ? `Limited data: the model learned from only ${selectedModel.ads} adverts for this vehicle, so estimates are less reliable.`
                : undefined
            }
          >
            <SelectInput
              id="model"
              value={form.model}
              onChange={(value) => chooseModel(value, models)}
              options={models.map((item) => ({ value: item.name, label: pretty(item.name) }))}
              placeholder={modelsLoading ? 'Loading models\u2026' : 'Choose a model'}
              disabled={!form.brand || modelsLoading}
              hasError={Boolean(errors.model)}
            />
          </Field>

          <div className="grid gap-6 sm:grid-cols-2">
            <Field label="Manufacturing year" htmlFor="year" error={errors.year}>
              <SelectInput
                id="year"
                value={form.year}
                onChange={(value) => setField('year', value)}
                options={yearOptions}
                placeholder="Choose a year"
                disabled={!selectedModel}
                hasError={Boolean(errors.year)}
              />
            </Field>

            <Field label="Engine capacity (cc)" htmlFor="engine_cc" error={errors.engine_cc}>
              <input
                id="engine_cc"
                type="number"
                inputMode="numeric"
                placeholder="e.g. 1500"
                value={form.engine_cc}
                onChange={(event) => setField('engine_cc', event.target.value)}
                disabled={!selectedModel}
                className={inputClass(Boolean(errors.engine_cc))}
              />
            </Field>
          </div>

          {selectedModel && selectedModel.engine_suggestions.length > 0 && (
            <div className="-mt-2 flex flex-wrap items-center gap-2 text-sm text-muted">
              <span>Common sizes:</span>
              {selectedModel.engine_suggestions.map((size) => (
                <button
                  key={size}
                  type="button"
                  onClick={() => setField('engine_cc', String(size))}
                  className={`rounded-full px-3 py-1 transition ${
                    Number(form.engine_cc) === size
                      ? 'bg-ink text-white'
                      : 'bg-surface text-ink hover:bg-black/10'
                  }`}
                >
                  {size} cc
                </button>
              ))}
            </div>
          )}

          <div className="grid gap-6 sm:grid-cols-2">
            <Field label="Fuel type" htmlFor="fuel_type" error={errors.fuel_type}>
              <SelectInput
                id="fuel_type"
                value={form.fuel_type}
                onChange={(value) => setField('fuel_type', value)}
                options={(selectedModel?.fuel_types || []).map((fuel) => ({
                  value: fuel,
                  label: pretty(fuel),
                }))}
                placeholder="Choose fuel type"
                disabled={!selectedModel}
                hasError={Boolean(errors.fuel_type)}
              />
            </Field>

            <Field label="Transmission" htmlFor="transmission" error={errors.transmission}>
              <SelectInput
                id="transmission"
                value={form.transmission}
                onChange={(value) => setField('transmission', value)}
                options={(selectedModel?.transmissions || []).map((item) => ({
                  value: item,
                  label: pretty(item),
                }))}
                placeholder="Choose transmission"
                disabled={!selectedModel}
                hasError={Boolean(errors.transmission)}
              />
            </Field>
          </div>

          {serverError && (
            <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700" role="alert">
              <p className="font-medium">{serverError.message}</p>
              {(serverError.details || []).length > 0 && (
                <ul className="mt-2 list-disc space-y-1 pl-5">
                  {serverError.details.map((detail) => (
                    <li key={detail}>{detail}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="btn-primary w-full text-base disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? 'Estimating\u2026' : 'Estimate price'}
          </button>

          <p className="text-center text-sm text-muted">
            The result is an estimate based on online asking prices, not a guaranteed selling price.
          </p>
        </form>
      )}
    </section>
  )
}