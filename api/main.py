from flask import Flask, request, jsonify
from flask_cors import CORS
from functools import wraps
from sqlalchemy import func
from sqlmodel import Session, select, delete
from app.db import engine, init_db
from app.models import Account, Category, Transaction, CreditCard, CardCharge, InstallmentLine, CardPayment
from app.card_logic import generate_schedule
from app.config import API_TOKEN
from datetime import date

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})
init_db()

def require_token(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer ") or auth.split(" ", 1)[1] != API_TOKEN:
            return jsonify({"detail": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return wrapper

@app.get("/health")
def health():
    return {"ok": True}

# ----- Cards -----
@app.get("/cards")
@require_token
def list_cards():
    with Session(engine) as s:
        rows = s.exec(select(CreditCard)).all()
        return [r.model_dump() for r in rows]

# ------- Accounts -------
@app.get("/accounts")
@require_token
def list_accounts():
    with Session(engine) as s:
        rows = s.exec(select(Account)).all()
        return jsonify([r.model_dump() for r in rows])

@app.post("/accounts")
@require_token
def create_account():
    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    acc_type = (data.get("type") or "cash").strip()  # libre: cash|bank|credit|wallet...
    if not name:
        return {"detail": "name es requerido"}, 400

    with Session(engine) as s:
        exists = s.exec(select(Account).where(Account.name == name)).first()
        if exists:
            return {"detail": "La cuenta ya existe"}, 409
        acc = Account(name=name, type=acc_type)
        s.add(acc); s.commit(); s.refresh(acc)
        return acc.model_dump(), 201

@app.delete("/accounts/<int:acc_id>")
@require_token
def delete_account(acc_id: int):
    with Session(engine) as s:
        acc = s.get(Account, acc_id)
        if not acc:
            return {"detail": "Account not found"}, 404

        cnt = s.exec(
            select(func.count(Transaction.id)).where(Transaction.account_id == acc_id)
        ).one()
        cnt = cnt[0] if isinstance(cnt, tuple) else cnt
        if cnt and cnt > 0:
            return {"detail": "No se puede borrar: hay transacciones usando esta cuenta"}, 409

        s.delete(acc); s.commit()
        return "", 204


# ------- Categories -------
@app.get("/categories")
@require_token
def list_categories():
    with Session(engine) as s:
        rows = s.exec(select(Category)).all()
        return jsonify([r.model_dump() for r in rows])

@app.post("/categories")
@require_token
def create_category():
    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    kind = (data.get("kind") or "expense").strip()
    if not name or kind not in ("expense", "income"):
        return {"detail": "name y kind (expense|income) son requeridos"}, 400

    with Session(engine) as s:
        exists = s.exec(select(Category).where(Category.name == name, Category.kind == kind)).first()
        if exists:
            return {"detail": "La categoría ya existe"}, 409
        cat = Category(name=name, kind=kind)
        s.add(cat); s.commit(); s.refresh(cat)
        return cat.model_dump(), 201

@app.delete("/categories/<int:cat_id>")
@require_token
def delete_category(cat_id: int):
    with Session(engine) as s:
        cat = s.get(Category, cat_id)
        if not cat:
            return {"detail": "Category not found"}, 404

        # ¿está en uso por transacciones?
        cnt = s.exec(
            select(func.count(Transaction.id)).where(Transaction.category_id == cat_id)
        ).one()
        cnt = cnt[0] if isinstance(cnt, tuple) else cnt
        if cnt and cnt > 0:
            return {"detail": "No se puede borrar: hay transacciones usando esta categoría"}, 409

        s.delete(cat); s.commit()
        return "", 204



# ------- Transactions -------
@app.get("/transactions")
@require_token
def list_transactions():
    """Query params: start, end (YYYY-MM-DD), category_id, account_id"""
    q_start = request.args.get("start")
    q_end = request.args.get("end")
    category_id = request.args.get("category_id", type=int)
    account_id = request.args.get("account_id", type=int)

    stmt = select(Transaction)
    if q_start:
        stmt = stmt.where(Transaction.date >= date.fromisoformat(q_start))
    if q_end:
        stmt = stmt.where(Transaction.date <= date.fromisoformat(q_end))
    if category_id:
        stmt = stmt.where(Transaction.category_id == category_id)
    if account_id:
        stmt = stmt.where(Transaction.account_id == account_id)

    with Session(engine) as s:
        rows = s.exec(stmt.order_by(Transaction.date.desc(), Transaction.id.desc())).all()
        return jsonify([r.model_dump() for r in rows])

@app.post("/transactions")
@require_token
def create_transaction():
    data = request.get_json()
    try:
        tx = Transaction(
            date=date.fromisoformat(data["date"]),
            amount=float(data["amount"]),
            description=data.get("description", ""),
            account_id=int(data["account_id"]),
            category_id=int(data["category_id"]),
        )
    except Exception as e:
        return jsonify({"detail": f"Bad request: {e}"}), 400

    from sqlmodel import Session
    with Session(engine) as s:
        s.add(tx)
        s.commit()
        s.refresh(tx)
        return jsonify(tx.model_dump()), 201

@app.delete("/transactions/<int:tx_id>")
@require_token
def delete_transaction(tx_id: int):
    with Session(engine) as s:
        tx = s.get(Transaction, tx_id)
        if not tx:
            return jsonify({"detail": "Not found"}), 404
        s.delete(tx)
        s.commit()
        return "", 204

@app.post("/cards")
@require_token
def create_card():
    data = request.get_json()
    card = CreditCard(
        name=data["name"],
        bank=data.get("bank"),
        credit_limit=data.get("credit_limit"),
        cut_day=int(data.get("cut_day", 20)),
        payment_day=int(data.get("payment_day", 7)),
    )
    with Session(engine) as s:
        s.add(card); s.commit(); s.refresh(card)
        return card.model_dump(), 201

# ----- Compras -----
@app.post("/cards/<int:card_id>/charges")
@require_token
def create_charge(card_id: int):
    data = request.get_json()
    with Session(engine) as s:
        card = s.get(CreditCard, card_id)
        if not card: return {"detail": "Card not found"}, 404

        mode = data.get("mode", "full")
        months = int(data.get("months", 1 if mode == "full" else 12))
        ch = CardCharge(
            card_id=card_id,
            purchase_date=date.fromisoformat(data["purchase_date"]),
            description=data.get("description", ""),
            total_amount=float(data["total_amount"]),
            mode=mode,
            months=months
        )
        s.add(ch); s.commit(); s.refresh(ch)

        schedule = generate_schedule(ch.purchase_date, card.cut_day, card.payment_day, ch.months, ch.total_amount)
        s.add_all([InstallmentLine(charge_id=ch.id, due_date=d, amount=a) for d, a in schedule])
        s.commit()
        return {"charge": ch.model_dump()}, 201

# ----- Pagos -----
@app.post("/cards/<int:card_id>/payments")
@require_token
def add_payment(card_id: int):
    data = request.get_json()
    pay = CardPayment(
        card_id=card_id,
        payment_date=date.fromisoformat(data["payment_date"]),
        amount=float(data["amount"]),
        notes=data.get("notes", "")
    )
    with Session(engine) as s:
        if not s.get(CreditCard, card_id): return {"detail":"Card not found"}, 404
        s.add(pay); s.commit(); s.refresh(pay)
        return pay.model_dump(), 201

@app.get("/cards/<int:card_id>/summary")
@require_token
def card_summary(card_id: int):
    """
    Resumen con asignación FIFO de pagos a mensualidades (incluye parciales).
    Campos devueltos:
      - raw_total: suma de TODAS las mensualidades generadas (antes de pagos)
      - payments_total: suma de pagos registrados
      - paid_allocated: pagos asignados efectivamente a mensualidades (capped)
      - balance: raw_total - paid_allocated   <-- usa este para el saldo real
      - due_this_month_total: total que vence este mes (antes de pagos)
      - due_this_month_remaining: lo pendiente de este mes DESPUÉS de pagos FIFO
      - utilization: balance / credit_limit (si hay límite)
      - upcoming: próximas mensualidades con su 'remaining_amount' (>0)
    """
    from datetime import date
    from sqlmodel import Session, select
    from app.models import CreditCard, CardCharge, InstallmentLine, CardPayment

    today = date.today()
    y, m = today.year, today.month

    with Session(engine) as s:
        card = s.get(CreditCard, card_id)
        if not card:
            return {"detail": "Card not found"}, 404

        lines = s.exec(
            select(InstallmentLine)
            .join(CardCharge, CardCharge.id == InstallmentLine.charge_id)
            .where(CardCharge.card_id == card_id)
        ).all()

        raw_total = round(sum(l.amount for l in lines), 2)

        pays = s.exec(select(CardPayment).where(CardPayment.card_id == card_id)).all()
        payments_total = round(sum(p.amount for p in pays), 2)

        payments_remaining = payments_total
        lines_sorted = sorted(lines, key=lambda x: x.due_date)
        remaining_by_id = {}
        paid_allocated = 0.0

        for ln in lines_sorted:
            if payments_remaining <= 0:
                remaining_by_id[ln.id] = ln.amount
                continue
            pay_here = min(ln.amount, payments_remaining)
            remaining = round(ln.amount - pay_here, 2)
            remaining_by_id[ln.id] = remaining
            payments_remaining = round(payments_remaining - pay_here, 2)
            paid_allocated = round(paid_allocated + pay_here, 2)

        balance = round(raw_total - paid_allocated, 2)
        if balance < 0:
            balance = 0.0

        due_this_month_total = round(
            sum(l.amount for l in lines if l.due_date.year == y and l.due_date.month == m), 2
        )
        due_this_month_remaining = round(
            sum(remaining_by_id[l.id] for l in lines if l.due_date.year == y and l.due_date.month == m), 2
        )

        utilization = None
        if card.credit_limit and card.credit_limit > 0:
            utilization = round(balance / card.credit_limit, 4)

        upcoming = sorted(
            [
                {
                    "line_id": l.id,
                    "due_date": l.due_date.isoformat(),
                    "amount": l.amount,
                    "remaining_amount": remaining_by_id[l.id],
                }
                for l in lines if remaining_by_id[l.id] > 0
            ],
            key=lambda x: x["due_date"]
        )[:6]

        return {
            "card": card.model_dump(),
            "raw_total": raw_total,
            "payments_total": payments_total,
            "paid_allocated": paid_allocated,
            "balance": balance,
            "due_this_month_total": due_this_month_total,
            "due_this_month_remaining": due_this_month_remaining,
            "utilization": utilization,
            "upcoming": upcoming,
        }

@app.delete("/cards/<int:card_id>")
@require_token
def delete_card(card_id: int):
    """
    Elimina una tarjeta y TODO lo relacionado:
    - Mensualidades (InstallmentLine)
    - Compras (CardCharge)
    - Pagos (CardPayment)
    """
    with Session(engine) as s:
        card = s.get(CreditCard, card_id)
        if not card:
            return {"detail": "Card not found"}, 404

        charge_ids = s.exec(
            select(CardCharge.id).where(CardCharge.card_id == card_id)
        ).all()

        if charge_ids:
            s.exec(
                delete(InstallmentLine).where(InstallmentLine.charge_id.in_(charge_ids))
            )
            s.exec(
                delete(CardCharge).where(CardCharge.id.in_(charge_ids))
            )

        s.exec(
            delete(CardPayment).where(CardPayment.card_id == card_id)
        )

        s.delete(card)
        s.commit()
        return "", 204


@app.post("/installments/<int:line_id>/mark_paid")
@require_token
def mark_line_paid(line_id: int):
    with Session(engine) as s:
        line = s.get(InstallmentLine, line_id)
        if not line: return {"detail":"Not found"}, 404
        line.paid = True
        s.add(line); s.commit()
        return {"ok": True}

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)

