
import pandas as pd
import sqlite3


# Connect to database
conn = sqlite3.connect('olympics.db')


# Load a table
def load_table(table_name):
    return pd.read_sql_query(
        f'SELECT * FROM "{table_name}"',
        conn
    )


# Save a cleaned table separately
def save_cleaned_table(df, table_name):
    df.to_sql(
        table_name + '_cleaned',
        conn,
        if_exists='replace',
        index=False
    )


# ==========================================================
# 1. PERSON TABLE CLEANING
# ==========================================================

def clean_person(person_df):

    print("\nPERSON TABLE CLEANING")
    print("-" * 60)

    print("Original records:", len(person_df))

    # Create a copy so the original data remains unchanged
    person_cleaned = person_df.copy()

    # Replace zero height and weight with missing values
    person_cleaned[['height', 'weight']] = (
        person_cleaned[['height', 'weight']].replace(0, pd.NA)
    )

    print("\nCLEANING VALIDATION")
    print("Missing height:",
          person_cleaned['height'].isnull().sum())

    print("Missing weight:",
          person_cleaned['weight'].isnull().sum())

    print("\nCleaned data preview:")
    print(person_cleaned.head(10))

    return person_cleaned


# ==========================================================
# 2. RUN CLEANING OPERATIONS
# ==========================================================

if __name__ == "__main__":

    # Load original person table
    person_df = load_table('person')

    # Apply cleaning function
    person_cleaned = clean_person(person_df)

    # Save cleaned table
    save_cleaned_table(person_cleaned, 'person')

    print("\nCleaned person table saved successfully!")

    # Validate saved table
    saved_df = load_table('person_cleaned')

    print("\nSAVED TABLE VALIDATION")
    print("Original records:", len(person_df))
    print("Cleaned records:", len(saved_df))
    print("Missing height:", saved_df['height'].isnull().sum())
    print("Missing weight:", saved_df['weight'].isnull().sum())

    print("\nNULL VALUE REPORT")
    print(saved_df.isnull().sum())

    print("\nOriginal person table remains unchanged.")

    conn.close()
