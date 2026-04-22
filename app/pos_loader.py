import pandas as pd
import os
from datetime import datetime, timezone
from .database import SessionLocal
from .models import Transaction
from sqlalchemy.dialects.sqlite import insert

POS_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "dataset", "pos_transactions.csv")

def load_pos_data():
    """Loads CSV into a DataFrame for backward compatibility."""
    path = POS_PATH if os.path.exists(POS_PATH) else "data/dataset/pos_transactions.csv"
    if os.path.exists(path):
        return pd.read_csv(path)
    return pd.DataFrame(columns=["store_id", "transaction_id", "timestamp", "basket_value"])

def sync_pos_to_db():
    """Syncs CSV transactions to the Transactions table."""
    df = load_pos_data()
    db = SessionLocal()
    try:
        for _, row in df.iterrows():
            ts = pd.to_datetime(row["timestamp"], utc=True).to_pydatetime()
            stmt = insert(Transaction).values(
                transaction_id=row["transaction_id"],
                store_id=row["store_id"],
                timestamp=ts,
                basket_value=row["basket_value"]
            ).on_conflict_do_nothing(index_elements=["transaction_id"])
            db.execute(stmt)
        db.commit()
    finally:
        db.close()
