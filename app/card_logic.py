from datetime import date, timedelta
from calendar import monthrange

def _add_months(d: date, n: int) -> date:
    y, m = d.year, d.month + n
    y += (m - 1) // 12
    m = ((m - 1) % 12) + 1
    day = min(d.day, monthrange(y, m)[1])
    return date(y, m, day)

def next_cycle_payment_day(purchase_date: date, cut_day: int, payment_day: int) -> date:
    """
    Regla simple: si compras ANTES del corte, pagas el siguiente payment_day;
    si compras DESPUÉS/EN el corte, pagas el payment_day del mes +2.
    """
    enters_this_cycle = purchase_date.day < cut_day
    base = _add_months(purchase_date.replace(day=payment_day), 1 if enters_this_cycle else 2)
    last = monthrange(base.year, base.month)[1]
    return base.replace(day=min(payment_day, last))

def generate_schedule(purchase_date: date, cut_day: int, payment_day: int, months: int, total: float):
    first_due = next_cycle_payment_day(purchase_date, cut_day, payment_day)
    monthly = round(total / months, 2)
    amounts = [monthly] * (months - 1) + [round(total - monthly*(months-1), 2)]
    return [ ( _add_months(first_due, i), amounts[i] ) for i in range(months) ]

