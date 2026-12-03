from server.database import get_connection, create_tables

# Demo drugs for V1. Each one has the code that is written on its NFC tag.
DRUGS = [
    ("Paracetamol", "NFC-001", "500 mg", "1-2 tablets every 4-6 hours. Max 8 tablets a day."),
    ("Ibuprofen", "NFC-002", "400 mg", "1 tablet every 6-8 hours with food."),
    ("Amoxicillin", "NFC-003", "500 mg", "1 capsule 3 times a day. Finish the whole course."),
    ("Omeprazole", "NFC-004", "20 mg", "1 capsule a day before breakfast."),
    ("Vitamin D3", "NFC-005", "1000 IU", "1 tablet a day with a meal."),
]

def seed_drugs():
    conn = get_connection()
    # INSERT OR IGNORE: skip a drug whose nfc_code is already in the table,
    # so running the script twice does not make duplicates.
    conn.executemany(
        "INSERT OR IGNORE INTO drugs (name, nfc_code, strength, instructions) VALUES (?, ?, ?, ?)",
        DRUGS,
    )
    conn.commit()
    conn.close()

if __name__ == "__main__":
    create_tables()
    seed_drugs()
    print("Demo drugs added!")
