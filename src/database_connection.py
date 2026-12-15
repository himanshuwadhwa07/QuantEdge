
import os
from pathlib import Path

import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():

    required_variables = [
        "DB_HOST",
        "DB_PORT",
        "DB_USER",
        "DB_PASSWORD",
        "DB_NAME"
    ]

    missing_variables = [
        variable
        for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing_variables:
        raise ValueError(
            "Missing environment variables: "
            + ", ".join(missing_variables)
        )

    connection = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        connection_timeout=10,
        autocommit=False
    )

    return connection


# ==========================================
# CONNECTION VERIFICATION
# ==========================================

def test_connection():

    connection = None
    cursor = None

    print("\n" + "=" * 60)
    print("QUANTEDGE - DATABASE CONNECTION TEST")
    print("=" * 60)

    try:

        connection = get_connection()

        if connection.is_connected():

            print("MySQL connection: SUCCESS")

            cursor = connection.cursor()

            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()[0]

            cursor.execute("SELECT DATABASE()")
            database = cursor.fetchone()[0]

            cursor.execute("SELECT CURRENT_USER()")
            user = cursor.fetchone()[0]

            print("MySQL version:", version)
            print("Connected database:", database)
            print("Application user:", user)

            cursor.execute(
                "SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'"
            )

            tables = cursor.fetchall()

            print("\nAVAILABLE DATABASE TABLES")

            for index, table in enumerate(
                tables, start=1
            ):
                print(f"{index:02d}. {table[0]}")

            print("\nTotal tables:", len(tables))

            if len(tables) != 22:
                raise RuntimeError(
                    "Expected 22 database tables."
                )

            print("\nAll database checks passed.")
            print("Python-to-MySQL integration successful.")

    except (Error, ValueError, RuntimeError) as error:

        print("\nConnection or validation failed:")
        print(error)

        raise

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None:
            if connection.is_connected():
                connection.close()

        print("Database connection closed.")

    print("=" * 60)


if __name__ == "__main__":
    test_connection()
