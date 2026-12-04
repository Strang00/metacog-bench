def calc_shipping(distance_km, weight_kg, express=False):
    """Расчёт стоимости доставки для интернет-магазина «Северный Мастер»."""
    base = 400 + distance_km * 10 + weight_kg * 20
    return round(base, 2)
