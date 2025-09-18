from sqlmodel import Session, select
from app.db import engine, init_db
from app.models import Account, Category

def seed():
    init_db()
    with Session(engine) as s:
        if not s.exec(select(Account)).first():
            s.add_all([
                Account(name="Efectivo", type="cash"),
                Account(name="Banco", type="bank"),
                Account(name="Tarjeta Crédito", type="credit"),
            ])
        if not s.exec(select(Category)).first():
            s.add_all([
                Category(name="Sueldo", kind="income"),
                Category(name="Comida", kind="expense"),
                Category(name="Transporte", kind="expense"),
                Category(name="Renta", kind="expense"),
            ])
        s.commit()

if __name__ == "__main__":
    seed()
    print("Semilla aplicada.")

