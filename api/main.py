from flask import Flask, request, jsonify
from flask_cors import CORS
from functools import wraps
from sqlalchemy import func
from sqlmodel import Session, select, delete
from app.db import engine, init_db
from app.models import Account, Category, Transaction, CreditCard, CardCharge, InstallmentLine, CardPayment, Transfer, Goal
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

    
def ensure_category(session: Session, kind: str, name: str) -> int:
    """Crea o devuelve la categoría (kind: 'income'|'expense')."""
    cat = session.exec(select(Category).where(Category.kind == kind, Category.name == name)).first()
    if not cat:
        cat = Category(kind=kind, name=name)
        session.add(cat); session.commit(); session.refresh(cat)
    return cat.id


@app.get("/health")
def health():
    return {"ok": True}

@app.get("/cards")
@require_token
def list_cards():
    with Session(engine) as s:
        rows = s.exec(select(CreditCard)).all()
        return [r.model_dump() for r in rows]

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
    acc_type = (data.get("type") or "cash").strip()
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

@app.post("/transfers")
@require_token
def create_transfer():
    """
    Crea una transferencia: genera 2 transacciones (debit/credit) y un registro Transfer.
    Body:
      {date, from_account_id, to_account_id, amount, description?}
    """
    data = request.get_json() or {}
    d = date.fromisoformat(data["date"])
    from_id = int(data["from_account_id"])
    to_id   = int(data["to_account_id"])
    amount  = float(data["amount"])
    desc    = (data.get("description") or "").strip()

    if amount <= 0 or from_id == to_id:
        return {"detail": "Monto > 0 y cuentas distintas"}, 400

    with Session(engine) as s:
        if not s.get(Account, from_id) or not s.get(Account, to_id):
            return {"detail": "Cuenta inexistente"}, 404

        # categorías por defecto
        cat_out = ensure_category(s, "expense", "Transfer Out")
        cat_in  = ensure_category(s, "income",  "Transfer In")

        # 1) registrar transacciones
        tx_out = Transaction(date=d, amount=-amount, description=f"[TR] {desc}",
                             account_id=from_id, category_id=cat_out)
        tx_in  = Transaction(date=d, amount= amount, description=f"[TR] {desc}",
                             account_id=to_id,   category_id=cat_in)
        s.add(tx_out); s.add(tx_in); s.commit(); s.refresh(tx_out); s.refresh(tx_in)

        # 2) registrar transferencia
        tr = Transfer(date=d, from_account_id=from_id, to_account_id=to_id,
                      amount=amount, description=desc,
                      from_tx_id=tx_out.id, to_tx_id=tx_in.id)
        s.add(tr); s.commit(); s.refresh(tr)

        return {"transfer": tr.model_dump(), "from_tx_id": tx_out.id, "to_tx_id": tx_in.id}, 201

@app.get("/transfers")
@require_token
def list_transfers():
    limit = int(request.args.get("limit", 50))
    with Session(engine) as s:
        trs = s.exec(select(Transfer).order_by(Transfer.id.desc()).limit(limit)).all()
        # resolver nombres de cuenta
        accs = {a.id: a for a in s.exec(select(Account)).all()}
        out = []
        for t in trs:
            it = t.model_dump()
            it["from_account_name"] = accs.get(t.from_account_id).name if accs.get(t.from_account_id) else str(t.from_account_id)
            it["to_account_name"]   = accs.get(t.to_account_id).name   if accs.get(t.to_account_id)   else str(t.to_account_id)
            out.append(it)
        return out

@app.delete("/transfers/<int:tr_id>")
@require_token
def delete_transfer(tr_id: int):
    with Session(engine) as s:
        tr = s.get(Transfer, tr_id)
        if not tr:
            return {"detail": "Transfer not found"}, 404
        # borra transacciones asociadas si existen
        if tr.from_tx_id:
            tx = s.get(Transaction, tr.from_tx_id)
            if tx: s.delete(tx)
        if tr.to_tx_id:
            tx = s.get(Transaction, tr.to_tx_id)
            if tx: s.delete(tx)
        s.delete(tr); s.commit()
        return "", 204

@app.post("/goals")
@require_token
def create_goal():
    """
    Crea un goal y su cuenta asociada 'Goal: <name>' (type='goal')
    Body: {name, target_amount, description?, due_date?}
    """
    d = request.get_json() or {}
    name = (d.get("name") or "").strip()
    target = float(d.get("target_amount", 0))
    if not name or target <= 0:
        return {"detail": "name y target_amount > 0 son requeridos"}, 400

    with Session(engine) as s:
        acc = Account(name=f"Goal: {name}", type="goal")
        s.add(acc); s.commit(); s.refresh(acc)

        goal = Goal(name=name, target_amount=target,
                    description=d.get("description",""),
                    due_date=date.fromisoformat(d["due_date"]) if d.get("due_date") else None,
                    account_id=acc.id)
        s.add(goal); s.commit(); s.refresh(goal)
        return goal.model_dump(), 201

@app.get("/goals")
@require_token
def list_goals():
    with Session(engine) as s:
        goals = s.exec(select(Goal).where(Goal.active == True)).all()
        txs = s.exec(select(Transaction)).all()
        by_acc = {}
        for t in txs:
            by_acc[t.account_id] = by_acc.get(t.account_id, 0.0) + float(t.amount)
        out = []
        for g in goals:
            current = round(by_acc.get(g.account_id, 0.0), 2)
            progress = min(max(current / g.target_amount, 0.0), 1.0) if g.target_amount else 0.0
            item = g.model_dump()
            item.update({"current_amount": current, "progress": progress})
            out.append(item)
        return out

@app.post("/goals/<int:goal_id>/contribute")
@require_token
def contribute_goal(goal_id: int):
    """
    Mueve dinero desde una cuenta a la cuenta del goal (usa transferencias).
    Body: {date, from_account_id, amount, description?}
    """
    d = request.get_json() or {}
    with Session(engine) as s:
        goal = s.get(Goal, goal_id)
        if not goal or not goal.active:
            return {"detail": "Goal not found"}, 404
    # Reutiliza la lógica de /transfers
    payload = {
        "date": d["date"],
        "from_account_id": int(d["from_account_id"]),
        "to_account_id": int(goal.account_id),
        "amount": float(d["amount"]),
        "description": f"Goal {goal_id}: {d.get('description','')}"
    }
    # llama internamente la función create_transfer
    with app.test_request_context(json=payload):
        resp = create_transfer()
        # marca goal_id en la transferencia recién creada
    with Session(engine) as s:
        tr_id = resp[0]["transfer"]["id"] if isinstance(resp, tuple) else resp["transfer"]["id"]
        tr = s.get(Transfer, tr_id); tr.goal_id = goal_id; s.add(tr); s.commit()
    return resp

@app.post("/goals/<int:goal_id>/withdraw")
@require_token
def withdraw_goal(goal_id: int):
    """
    Mueve dinero desde la cuenta del goal a otra cuenta.
    Body: {date, to_account_id, amount, description?}
    """
    d = request.get_json() or {}
    with Session(engine) as s:
        goal = s.get(Goal, goal_id)
        if not goal or not goal.active:
            return {"detail": "Goal not found"}, 404
    payload = {
        "date": d["date"],
        "from_account_id": int(goal.account_id),
        "to_account_id": int(d["to_account_id"]),
        "amount": float(d["amount"]),
        "description": f"Goal {goal_id}: {d.get('description','')}"
    }
    with app.test_request_context(json=payload):
        resp = create_transfer()
        with Session(engine) as s:
            tr_id = resp[0]["transfer"]["id"] if isinstance(resp, tuple) else resp["transfer"]["id"]
            tr = s.get(Transfer, tr_id); tr.goal_id = goal_id; s.add(tr); s.commit()
    return resp

@app.delete("/goals/<int:goal_id>")
@require_token
def delete_goal(goal_id: int):
    """
    Elimina goal si su cuenta está en cero (o 'force=1' para forzar).
    """
    force = request.args.get("force") == "1"
    with Session(engine) as s:
        g = s.get(Goal, goal_id)
        if not g:
            return {"detail": "Goal not found"}, 404
        # saldo de la cuenta del goal
        bal = sum(t.amount for t in s.exec(select(Transaction).where(Transaction.account_id == g.account_id)).all())
        if not force and round(bal, 2) != 0.0:
            return {"detail": f"No se puede borrar: saldo {bal:.2f} en la cuenta del goal. Usa ?force=1 si realmente quieres."}, 409
        # opcional: marca inactivo y conserva historial
        g.active = False
        s.add(g); s.commit()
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

