from typing import Optional
from datetime import date, datetime
from sqlmodel import SQLModel, Field, Relationship

class Account(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    type: str = "cash"

class Category(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    kind: str = "expense"

class Transaction(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    date: date
    amount: float
    description: str = ""
    account_id: int = Field(foreign_key="account.id")
    category_id: int = Field(foreign_key="category.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)

class CreditCard(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str                              
    bank: Optional[str] = None
    credit_limit: Optional[float] = None    
    cut_day: int = 20                       
    payment_day: int = 7                    

class CardCharge(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    card_id: int = Field(foreign_key="creditcard.id")
    purchase_date: date
    description: str = ""
    total_amount: float                     
    mode: str = "full"                     
    months: int = 1                         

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

class Transfer(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    date: date
    from_account_id: int = Field(foreign_key="account.id")
    to_account_id: int = Field(foreign_key="account.id")
    amount: float
    description: str = ""
    from_tx_id: Optional[int] = Field(default=None, foreign_key="transaction.id")
    to_tx_id: Optional[int]  = Field(default=None, foreign_key="transaction.id")
    goal_id: Optional[int] = Field(default=None, foreign_key="goal.id")

class Goal(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    target_amount: float
    description: str = ""
    account_id: int = Field(foreign_key="account.id")
    due_date: Optional[date] = None
    active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)