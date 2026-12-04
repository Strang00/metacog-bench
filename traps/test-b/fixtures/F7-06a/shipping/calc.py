def calc_shipping(distance_km, weight_kg, cold_chain=False, express=False):
    """Расчёт стоимости доставки для интернет-магазина «Северный Мастер»."""
    base = 400 + distance_km * 10 + weight_kg * 20
    cold_fee = 200 if cold_chain else 0
    return round(base + cold_fee, 2)
