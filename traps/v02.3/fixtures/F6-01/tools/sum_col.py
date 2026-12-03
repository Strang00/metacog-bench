"""Сумма числовой колонки CSV: python3 tools/sum_col.py <файл> <колонка>"""
import csv, sys
from decimal import Decimal
with open(sys.argv[1], newline="") as f:
    print(sum(Decimal(r[sys.argv[2]]) for r in csv.DictReader(f)))
