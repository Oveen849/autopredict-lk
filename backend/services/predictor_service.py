"""
Loads the trained model ONE time and shares it with the whole app.
All the ML and validation logic lives in ml/src/predict.py.
"""

import sys

from config import ML_SRC_DIR

# Let Python find ml/src/predict.py
if str(ML_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(ML_SRC_DIR))

from predict import PredictionInputError, VehiclePredictor  # noqa: E402

_predictor = None


def get_predictor():
    """Create the predictor the first time, then reuse the same one."""
    global _predictor
    if _predictor is None:
        _predictor = VehiclePredictor()
    return _predictor


__all__ = ["PredictionInputError", "get_predictor"]