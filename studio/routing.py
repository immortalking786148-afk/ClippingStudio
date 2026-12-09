"""Explicitly opt-in ordering for already configured local models."""
import os


def order(models, cards, threshold, enabled, local):
    models = list(models)
    if not enabled or not local or len(models) < 2 or len(cards) != 1:
        return models
    card = cards[0]
    if card["total_mib"] - card["used_mib"] < threshold:
        # Owner puts the smaller model last. Only order changes, never provider.
        return [models[-1]] + models[:-1]
    return models


def enabled():
    return os.environ.get("PEAKCUT_LOCAL_MODEL_ROUTING", "0") == "1"
