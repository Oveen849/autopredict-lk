# AutoPredict LK

Estimate the second-hand price of a vehicle in Sri Lanka, in Sri Lankan rupees, with a machine learning model I trained myself. No third-party prediction API is used.

![Home page](docs/screenshots/home.png)

| Predict | Result | Analytics |
|---|---|---|
| ![Predict](docs/screenshots/predict.png) | ![Result](docs/screenshots/result.png) | ![Dashboard](docs/screenshots/dashboard.png) |

**Live demo:** https://autopredict-lk.vercel.app
(The site runs on free hosting, so the first visit after a quiet period can take a few seconds.)

## What it does

- Choose a brand, model, year, fuel type, transmission and engine size, and get an estimated price in LKR.
- Only accepts values the model has real data for, so unsupported or unreasonable input is rejected with a clear message instead of producing a misleading price.
- Warns when the estimate rests on little data.
- Analytics dashboard with the number of predictions, average price, popular brands, and price and year distributions.

## How it works

~~~text
Dataset -> cleaning -> 4 models compared -> Random Forest chosen -> saved with Joblib
                                                                          |
React website <--> Flask REST API ----------------------------------------+
                        |
                   SQLAlchemy database (SQLite)
~~~

1. **Data:** about 9,800 Sri Lankan used-car adverts (December 2024 to February 2025).
2. **Cleaning:** removed re-posted adverts, new and leased cars, vehicles older than 1995 and unrealistic prices. Model variants were grouped into model families, and families with fewer than 30 adverts were dropped. 6,318 adverts remained.
3. **Models:** Linear Regression, Decision Tree, Random Forest and Gradient Boosting were trained on 80% of the data, predicting the logarithm of the price, and compared on the hidden 20%.
4. **Serving:** the winning model and its preprocessing are saved as one pipeline, so training and prediction use identical steps. The API loads it once at start-up.

## Results

| Model | R² (test) | R² (5-fold cross-validation) | Average error | Typical error |
|---|---|---|---|---|
| Linear Regression | 0.950 | 0.943 | 4.30 lakhs | 5.7% |
| Decision Tree | 0.946 | 0.944 | 4.18 lakhs | 4.5% |
| **Random Forest** | **0.967** | **0.964** | **3.03 lakhs** | **3.5%** |
| Gradient Boosting | 0.959 | 0.957 | 3.64 lakhs | 4.4% |

(1 lakh = Rs. 100,000. The test set has 1,264 adverts the model never saw during training.)

A check found that 31% of the test adverts have an identical twin in the training data (same details and same price). Measured only on the test adverts **without** a twin, the Random Forest scores **R² 0.954, average error 3.64 lakhs (about Rs. 364,000), typical error 4.5%**. These cautious numbers are the ones to quote.

## Limitations

- **Asking prices, not selling prices.** The data comes from online adverts.
- **Dates:** the adverts are from December 2024 to February 2025, so the market has moved since.
- **Mileage is not used.** The dataset's mileage column turned out to be calculated from the vehicle's age (exactly 11,000 km per year in every row), so it carried no information.
- **Condition, trim level and options are unknown** to the model.
- **Variants are grouped into families**, for example every Wagon R variant.
- **Models with fewer than 100 adverts** are marked as limited-data and are less reliable.
- **Very recent cars are barely covered**: very few adverts are 5 years old or newer.
- Honda Vezel, one of the vehicles I wanted to support, is not in the dataset, so it is not supported.

## Tech stack

| Part | Technologies |
|---|---|
| Machine learning | Python, pandas, NumPy, scikit-learn, Matplotlib, Joblib |
| Backend | Flask, Flask-CORS, Flask-SQLAlchemy |
| Frontend | React, Vite, Tailwind CSS, React Router, Recharts |
| Database | SQLite |
| Testing | pytest, an API smoke test |

## Project structure

~~~text
autopredict-lk/
  ml/               data cleaning, training, evaluation, saved model
    src/            preprocessing.py, features.py, train.py, evaluate.py, save_model.py, predict.py
    reports/        charts and the model comparison
    saved_models/   the trained pipeline, its metadata and the vehicle catalog
  backend/          Flask API (routes, services, database models, tests, tools)
  frontend/         React website
  docs/screenshots/
  index.py          entry point used by the deployed API
~~~

## Run it locally (Windows PowerShell)

The trained model is included, so you can skip step 2.

**1. Get the dataset** (only needed to retrain): download it from https://www.kaggle.com/datasets/prasadnirmal/srilankan-second-vehiclecar-price-dataset and put `car_price_dataset.csv` in `ml/dataset/`.

**2. Train (optional):**

~~~powershell
cd ml
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src/train.py        # compares the four models
python src/evaluate.py     # detailed checks of the winner
python src/save_model.py   # saves the final model
~~~

**3. API:**

~~~powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py              # http://127.0.0.1:5000
~~~

**4. Website:**

~~~powershell
cd frontend
npm install
npm run dev                # http://localhost:5173
~~~

## Tests

~~~powershell
cd backend
python -m pip install -r requirements-dev.txt
python -m pytest -v                # 28 automated tests, no server needed
python tools/smoke_test.py         # 38 checks against a running API
~~~

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Is the API up and the model loaded? |
| POST | `/api/predict` | Estimate a price |
| GET | `/api/vehicles/brands` | Supported brands |
| GET | `/api/vehicles/models?brand=TOYOTA` | Supported models, years, fuel types, transmissions |
| GET | `/api/model-info` | Model details, scores and limitations |
| GET | `/api/analytics` | Statistics about predictions made |

Example request:

~~~json
{ "brand": "TOYOTA", "model": "AQUA", "year": 2014, "engine_cc": 1500,
  "transmission": "AUTOMATIC", "fuel_type": "HYBRID" }
~~~

Example response:

~~~json
{ "success": true, "predicted_price": 7680000, "currency": "LKR",
  "message": "Estimated vehicle market price", "warnings": [] }
~~~

## Deployment

- **Website:** Vercel (React and Vite), project root `frontend`.
- **API:** a second Vercel project (Flask on Python 3.14). The project root is the repository root and the entry point is `index.py`, which loads `backend/app.py`.
- The dashboard's data is kept in a temporary SQLite file on the deployed API, so its counts can reset. A PostgreSQL database would make them permanent.

## Data source

The model was trained on a public Kaggle dataset of Sri Lankan used-car adverts:
https://www.kaggle.com/datasets/prasadnirmal/srilankan-second-vehiclecar-price-dataset

Licence: see the dataset's page on Kaggle. The prices in it are asking prices from online adverts.

## What I learned

Through this project, I learned how to prepare real-world data for machine learning and train different regression models. I learned why data quality is important after discovering that the mileage column contained calculated values. I also gained experience building a Flask API, connecting it to a React frontend, writing automated tests, and preparing a full-stack ML application for deployment.