import sqlite3

def diag_and_reset():
    conn = sqlite3.connect('store.db')
    c = conn.cursor()

    # 1. Check VIS_357 events
    print("--- VIS_357 Event History ---")
    c.execute("SELECT event_type, zone_id, timestamp FROM events WHERE visitor_id='VIS_357' AND store_id='STORE_001' ORDER BY timestamp")
    for row in c.fetchall():
        print(row)

    # 2. Check Session States
    print("\n--- Session States ---")
    c.execute("SELECT visitor_id, state, zones_visited, has_purchased FROM sessions WHERE store_id='STORE_001' LIMIT 10")
    for row in c.fetchall():
        print(row)

    # 3. Reset Transactions
    print("\n--- Resetting Transactions ---")
    conn.execute("UPDATE transactions SET visitor_id = NULL")
    conn.commit()
    print("Transactions reset successfully.")

    conn.close()

if __name__ == "__main__":
    diag_and_reset()
