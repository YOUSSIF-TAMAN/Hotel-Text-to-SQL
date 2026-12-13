from functools import lru_cache

from app.db import get_connection

ALLOWED_TABLES = [
    "vw_Reservation_Hotel",
    "vw_Room_Hotel",
    "vw_Payment_Detail",
    "vw_Service_Delivery_Line",
    "vw_Hotel_Summary",
]
HIDDEN_COLUMNS = ["Passport_number", "Phone", "Salary"]


@lru_cache(maxsize=1)
def get_schema():
    table_list = ", ".join(f"'{t}'" for t in ALLOWED_TABLES)
    query = f"""
        SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = 'dbo'
          AND TABLE_NAME IN ({table_list})
        ORDER BY TABLE_NAME, ORDINAL_POSITION
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(query)
        tables = {}
        for table, column, dtype in cur.fetchall():
            if column in HIDDEN_COLUMNS:
                continue
            tables.setdefault(table, []).append(f"{column} ({dtype})")
        return tables
    finally:
        conn.close()


@lru_cache(maxsize=1)
def get_allowed_values():
    columns = {
        "Reservation_status": "vw_Reservation_Hotel",
        "Room_status": "vw_Room_Hotel",
        "Payment_status": "vw_Payment_Detail",
        "Payment_method": "vw_Payment_Detail",
        "City": "vw_Hotel_Summary",
    }
    conn = get_connection()
    try:
        result = {}
        for column, view in columns.items():
            try:
                cur = conn.cursor()
                cur.execute(
                    f"SELECT DISTINCT {column} FROM dbo.{view} "
                    f"WHERE {column} IS NOT NULL ORDER BY {column}"
                )
                result[column] = [row[0] for row in cur.fetchall()]
                cur.close()
            except Exception as exc:
                print(f"[schema] skipped {column} in {view}: {exc}")
                try:
                    conn.rollback()
                except Exception:
                    pass
                result[column] = []
        return result
    finally:
        conn.close()


if __name__ == "__main__":
    for name, cols in get_schema().items():
        print(f"{name}({', '.join(cols)})")
    print()
    for column, values in get_allowed_values().items():
        print(f"{column}: {', '.join(str(value) for value in values)}")