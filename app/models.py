from typing import Optional
from datetime import date, datetime
from sqlmodel import SQLModel, Field, Relationship

class Account(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    type: str = "cash"  # cash, bank, credit, wallet...

class Category(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    kind: str = "expense"  # expense | income

class Transaction(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    date: date
    amount: float  # positivo ingresos, negativo gastos (o separa por kind)
    description: str = ""
    account_id: int = Field(foreign_key="account.id")
    category_id: int = Field(foreign_key="category.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)

class CreditCard(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str                               # Ej: "BBVA Azul"
    bank: Optional[str] = None
    credit_limit: Optional[float] = None    # opcional
    cut_day: int = 20                       # día de corte (1..28 aprox)
    payment_day: int = 7                    # día de pago (1..28 aprox)

class CardCharge(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    card_id: int = Field(foreign_key="creditcard.id")
    purchase_date: date
    description: str = ""
    total_amount: float                     # monto total de la compra
    mode: str = "full"                      # 'full' | 'installments'
    months: int = 1                         # 1 para full, N para MSI

class InstallmentLine(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    charge_id: int = Field(foreign_key="cardcharge.id")
    due_date: date
    amount: float
    paid: bool = False

class CardPayment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    card_id: int = Field(foreign_key="creditcard.id")
    payment_date: date
    amount: float
    notes: str = ""

