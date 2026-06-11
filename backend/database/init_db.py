import sqlite3
import os

from database.thermo_data import FORMATION_ENTHALPIES, STANDARD_ENTROPIES, BOND_ENERGIES

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chemistry.db")


def get_connection():
    return sqlite3.connect(DB_PATH)


def init_database():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS formation_enthalpies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            formula TEXT NOT NULL UNIQUE,
            name TEXT,
            delta_hf REAL NOT NULL,
            state TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS standard_entropies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            formula TEXT NOT NULL UNIQUE,
            entropy REAL NOT NULL,
            state TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bond_energies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bond_type TEXT NOT NULL UNIQUE,
            energy REAL NOT NULL
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM formation_enthalpies")
    if cursor.fetchone()[0] == 0:
        for formula, name, delta_hf, state in FORMATION_ENTHALPIES:
            cursor.execute(
                "INSERT OR IGNORE INTO formation_enthalpies (formula, name, delta_hf, state) VALUES (?, ?, ?, ?)",
                (formula, name, delta_hf, state),
            )

    cursor.execute("SELECT COUNT(*) FROM standard_entropies")
    if cursor.fetchone()[0] == 0:
        for formula, entropy in STANDARD_ENTROPIES:
            state = formula.split("(")[-1].rstrip(")") if "(" in formula else "g"
            cursor.execute(
                "INSERT OR IGNORE INTO standard_entropies (formula, entropy, state) VALUES (?, ?, ?)",
                (formula, entropy, state),
            )

    cursor.execute("SELECT COUNT(*) FROM bond_energies")
    if cursor.fetchone()[0] == 0:
        for bond_type, energy in BOND_ENERGIES:
            cursor.execute(
                "INSERT OR IGNORE INTO bond_energies (bond_type, energy) VALUES (?, ?)",
                (bond_type, energy),
            )

    conn.commit()
    conn.close()
