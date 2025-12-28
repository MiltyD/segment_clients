from datetime import date
import psycopg2, datetime
import pandas as pd


def connect_to_db():
    return psycopg2.connect(
        host="localhost",
        port="5432",
        dbname="restaurant",
        user="postgres", 
        password="1234",
    )

conn = connect_to_db()
cursor = conn.cursor()

query = """
SELECT
    c.id AS client_id,
    o.id AS order_id,
    o.total_amount,
    o.order_date
FROM clients c
LEFT JOIN orders o ON c.id = o.client_id
"""

df = pd.read_sql_query(query, conn)

today = date.today()
summary = []

for client_id in df["client_id"].unique():
    data = df[df["client_id"] == client_id]

    orders_count = data["order_id"].nunique()
    total_spent = data["total_amount"].sum()
    avg_check = data["total_amount"].mean()
    last_order = data["order_date"].max()

    # Частота
    if orders_count >= 5:
        freq_seg = "Постоянный клиент"
    elif orders_count >= 2:
        freq_seg = "Активный клиент"
    elif orders_count == 1:
        freq_seg = "Разовый клиент"
    else:
        freq_seg = "Потенциальный клиент"

    # Ценность
    if avg_check and avg_check >= 1000:
        val_seg = "Премиальный клиент"
    elif avg_check and avg_check >= 500:
        val_seg = "Средний чек"
    else:
        val_seg = "Эконом-клиент"

    # Активность
    if pd.notna(last_order):
        last_order_date = last_order.date() if hasattr(last_order, 'date') else datetime.strptime(str(last_order), "%Y-%m-%d").date()
        days = (today - last_order_date).days

        if days <= 30:
            act_seg = "Активный"
        elif days <= 90:
            act_seg = "Спящий"
        else:
            act_seg = "Потерянный"
    else:
        act_seg = "Без заказов"

    summary.append((
        int(client_id),
        int(orders_count),
        float(total_spent) if not pd.isna(total_spent) else 0.0,
        float(avg_check) if not pd.isna(avg_check) else 0.0,
        last_order_date if pd.notna(last_order) else None,
        freq_seg,
        val_seg,
        act_seg,
        today
    ))

cursor.execute("DELETE FROM client_summary")

insert_query = """
INSERT INTO client_summary
(client_id, orders_count, total_spent, avg_check, last_order_date,
 segment_frequency, segment_value, segment_activity, updated_at)
VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
"""

for row in summary:
    cursor.execute(insert_query, row)

conn.commit()
cursor.close()
conn.close()

print("Итоговая аналитическая таблица обновлена")
