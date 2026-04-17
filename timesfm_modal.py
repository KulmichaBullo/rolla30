"""TimesFM Cloud Inference via Modal — Rolla30 forecast backend."""
import modal

# Create the Modal app
app = modal.App("rolla30-timesfm")

# GPU image with TimesFM dependencies
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install(
        "torch",
        "timesfm",
        "huggingface_hub",
        "numpy",
        "fastapi[standard]",
        extra_index_url="https://download.pytorch.org/whl/cu121",
    )
)

# Volume to cache the model (avoids re-downloading)
model_cache = modal.Volume.from_name("timesfm-cache", create_if_missing=True)


@app.function(
    image=image,
    gpu="T4",
    volumes={"/model_cache": model_cache},
    timeout=300,
    scaledown_window=60,
)
def predict(prices: list[float], horizon: int = 24) -> dict:
    """Run TimesFM prediction on price data.
    
    Args:
        prices: List of closing prices (at least 128 recommended)
        horizon: Number of future steps to predict
    
    Returns:
        Dict with forecast point predictions and quantiles
    """
    import os
    os.environ["HF_HOME"] = "/model_cache"
    os.environ["TRANSFORMERS_CACHE"] = "/model_cache"
    import timesfm
    import numpy as np

    # Load model (cached after first run)
    tfm = timesfm.TimesFm(
        hparams=timesfm.TimesFmHparams(
            backend="gpu",
            per_core_batch_size=32,
            horizon_len=horizon,
            num_layers=50,
            use_positional_embedding=True,
            context_len=512,
        ),
        checkpoint=timesfm.TimesFmCheckpoint(
            huggingface_repo_id="google/timesfm-2.0-500m-pytorch"
        ),
    )

    # Prepare input — TimesFM expects 2D array [num_series, context_len]
    input_data = np.array(prices, dtype=np.float32).reshape(1, -1)

    # Run forecast
    point_forecast, quantile_forecast = tfm.forecast(input_data)

    # Convert to serializable format
    forecast_prices = point_forecast[0].tolist()
    
    # Extract quantiles (10th, 50th, 90th percentile)
    quantiles = {}
    if quantile_forecast is not None and len(quantile_forecast) > 0:
        q = quantile_forecast[0]  # shape: [horizon, num_quantiles]
        if q.shape[1] >= 3:
            quantiles = {
                "q10": q[:, q.shape[1] // 4].tolist(),
                "q50": q[:, q.shape[1] // 2].tolist(),
                "q90": q[:, 3 * q.shape[1] // 4].tolist(),
            }

    return {
        "forecast": forecast_prices,
        "quantiles": quantiles,
        "horizon": horizon,
        "input_length": len(prices),
    }


@app.function(image=image, timeout=300)
@modal.fastapi_endpoint(method="POST")
def forecast_endpoint(body: dict) -> dict:
    """Web endpoint for forecast requests.
    
    POST body: {"prices": [...], "horizon": 24}
    Returns: {"forecast": [...], "quantiles": {...}}
    """
    prices = body.get("prices", [])
    horizon = body.get("horizon", 24)
    
    if len(prices) < 32:
        return {"error": "Need at least 32 prices for prediction"}
    
    return predict.remote(prices, horizon)
