import math


def calculate_delivery(weight_kg, distance_km, is_fragile=False, promo_code=None):
    """Черновой расчёт стоимости доставки."""
    return 350 + 25 * math.ceil(weight_kg)
