import numpy as np

_chronos = None


def _get_chronos():
    global _chronos
    if _chronos is None:
        from chronos import BaseChronosPipeline
        _chronos = BaseChronosPipeline.from_pretrained(
            "amazon/chronos-bolt-small",
            device_map="cpu",
        )
    return _chronos


def naive_forecast(values, horizon):
    return {"median": np.repeat(values[-1], horizon)}


def chronos_forecast(values, horizon):
    import torch
    pipe = _get_chronos()
    context = torch.tensor(values, dtype=torch.float32)
    quantiles, _ = pipe.predict_quantiles(
        context,
        prediction_length=horizon,
        quantile_levels=[0.1, 0.5, 0.9],
    )
    q = quantiles[0].detach().cpu().numpy()
    return {"median": q[:, 1], "q10": q[:, 0], "q90": q[:, 2]}


MODELS = {
    "Naive": naive_forecast,
    "Chronos-Bolt": chronos_forecast,
}