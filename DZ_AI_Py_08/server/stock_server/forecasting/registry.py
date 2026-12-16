from ..config import Settings
from .base import ForecastModel
from .chronos import ChronosBoltModel
from .naive import NaiveModel


def build_registry(settings: Settings) -> dict[str, ForecastModel]:
    models: list[ForecastModel] = [
        NaiveModel(),
        ChronosBoltModel(model_id=settings.chronos_model_id, device=settings.chronos_device),
    ]
    return {model.name: model for model in models}
