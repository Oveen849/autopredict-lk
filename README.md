## What I learned

- **Data quality comes first.** The dataset's mileage column turned out to be calculated from each vehicle's age (exactly 11,000 km per year), so it carried no real information. I left it out instead of letting the model learn from it.
- **A good score can be too good.** About 31% of my test adverts had an identical twin in the training data, so I report the more cautious score (R² 0.954) instead of the higher one (0.967).
- **Machine learning is more than training a model.** I cleaned and grouped real-world data, compared four regression models using cross-validation, and saved the model together with its preprocessing so training and prediction use identical steps.
- **A model must be able to say no.** Checking years, engine sizes and fuel types against the training data stopped it from giving confident prices for vehicles it had never seen.
- **Shipping is its own skill.** I built a Flask API, connected it to a React website, wrote 28 automated tests and 38 API checks, and deployed both parts on Vercel after my first hosting choice asked for a credit card.