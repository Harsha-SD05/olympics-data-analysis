
import pandas as pd
import sqlite3


# ==========================================================
# DATABASE CONNECTION
# ==========================================================

conn = sqlite3.connect('olympics.db')


# ==========================================================
# REUSABLE FUNCTIONS
# ==========================================================

def load_table(table_name):
    return pd.read_sql_query(
        f'SELECT * FROM "{table_name}"',
        conn
    )


def show_result(title, df):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)

    if len(df) == 0:
        print("No records found.")
    else:
        print(df.to_string(index=False))


# ==========================================================
# 1. AVAILABLE ORIGINAL TABLES
# ==========================================================

tables = pd.read_sql_query("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
      AND name NOT LIKE '%_cleaned'
    ORDER BY name
""", conn)

show_result("AVAILABLE ORIGINAL TABLES", tables)


# ==========================================================
# 2. COMMON INVESTIGATION FOR ALL 11 TABLES
# ==========================================================

for table_name in tables['name']:

    df = load_table(table_name)

    print("\n" + "#" * 90)
    print("TABLE INVESTIGATION:", table_name.upper())
    print("#" * 90)

    print("\nTOTAL RECORDS:", len(df))
    print("TOTAL COLUMNS:", len(df.columns))

    # 1. Data information
    print("\n1. DATA INFORMATION")
    df.info()

    # 2. Statistical summary
    print("\n2. STATISTICAL SUMMARY")
    print(df.describe(include='all'))

    # 3. Exact duplicate rows
    print("\n3. EXACT DUPLICATE ROWS")
    print("Duplicate rows:", df.duplicated().sum())

    # 4. Duplicate ID check
    print("\n4. DUPLICATE ID CHECK")

    if 'id' in df.columns:
        print("Duplicate IDs:", df['id'].duplicated().sum())
    else:
        print("No single ID column. Composite-key investigation may be required.")

    # 5. Missing values
    print("\n5. MISSING VALUES")
    print(df.isnull().sum())


# ==========================================================
# 3. PERSON TABLE - TARGETED INVESTIGATION
# ==========================================================

person_df = load_table('person')

print("\n" + "=" * 80)
print("PERSON TABLE - ZERO VALUE INVESTIGATION")
print("=" * 80)

print("Zero height:", (person_df['height'] == 0).sum())
print("Zero weight:", (person_df['weight'] == 0).sum())

both_missing = (
    (person_df['height'] == 0) &
    (person_df['weight'] == 0)
).sum()

height_only = (
    (person_df['height'] == 0) &
    (person_df['weight'] != 0)
).sum()

weight_only = (
    (person_df['height'] != 0) &
    (person_df['weight'] == 0)
).sum()

print("\nHEIGHT AND WEIGHT ANALYSIS")
print("Both missing:", both_missing)
print("Only height missing:", height_only)
print("Only weight missing:", weight_only)


# ==========================================================
# 4. GAMES_COMPETITOR TABLE - TARGETED INVESTIGATION
# ==========================================================

games_competitor_df = load_table('games_competitor')

print("\n" + "=" * 80)
print("GAMES_COMPETITOR - AGE INVESTIGATION")
print("=" * 80)

print("Missing age:", games_competitor_df['age'].isnull().sum())
print("Zero age:", (games_competitor_df['age'] == 0).sum())
print("Minimum age:", games_competitor_df['age'].min())
print("Maximum age:", games_competitor_df['age'].max())
print("Average age:", round(games_competitor_df['age'].mean(), 2))


# ----------------------------------------------------------
# AGE OUTLIER INVESTIGATION - IQR METHOD
# ----------------------------------------------------------

Q1 = games_competitor_df['age'].quantile(0.25)
Q3 = games_competitor_df['age'].quantile(0.75)
IQR = Q3 - Q1

lower_limit = Q1 - (1.5 * IQR)
upper_limit = Q3 + (1.5 * IQR)

outliers = games_competitor_df[
    (games_competitor_df['age'] < lower_limit) |
    (games_competitor_df['age'] > upper_limit)
]

lower_outliers = games_competitor_df[
    games_competitor_df['age'] < lower_limit
]

upper_outliers = games_competitor_df[
    games_competitor_df['age'] > upper_limit
]

print("\nAGE OUTLIER INVESTIGATION")
print("Q1:", Q1)
print("Q3:", Q3)
print("IQR:", IQR)
print("Lower limit:", lower_limit)
print("Upper limit:", upper_limit)
print("Total outliers:", len(outliers))
print("Lower outliers:", len(lower_outliers))
print("Upper outliers:", len(upper_outliers))


# ----------------------------------------------------------
# INSPECT 20 OLDEST PARTICIPANTS
# ----------------------------------------------------------

oldest_athletes = games_competitor_df.sort_values(
    by='age',
    ascending=False
)

show_result(
    "20 OLDEST PARTICIPATION RECORDS",
    oldest_athletes.head(20)
)


# ----------------------------------------------------------
# INVESTIGATE PARTICIPANT AGED 97
# ----------------------------------------------------------

athlete_details = pd.read_sql_query("""
    SELECT
        p.id AS person_id,
        p.full_name,
        p.gender,
        gc.age,
        g.games_year,
        g.games_name,
        g.season
    FROM games_competitor gc
    JOIN person p
        ON gc.person_id = p.id
    JOIN games g
        ON gc.games_id = g.id
    WHERE gc.age = 97
""", conn)

show_result("DETAILS OF PARTICIPANT AGED 97", athlete_details)


# ----------------------------------------------------------
# FIND EVENT AND SPORT OF PARTICIPANT AGED 97
# ----------------------------------------------------------

event_details = pd.read_sql_query("""
    SELECT
        ce.competitor_id,
        e.event_name,
        s.sport_name,
        m.medal_name
    FROM competitor_event ce
    JOIN event e
        ON ce.event_id = e.id
    JOIN sport s
        ON e.sport_id = s.id
    JOIN medal m
        ON ce.medal_id = m.id
    WHERE ce.competitor_id = 171002
""", conn)

show_result(
    "EVENT DETAILS - PARTICIPANT AGED 97",
    event_details
)


# ----------------------------------------------------------
# AGE OUTLIERS BY SPORT
# ----------------------------------------------------------

outlier_details = pd.read_sql_query("""
    SELECT
        s.sport_name,
        COUNT(DISTINCT gc.id) AS unique_participations
    FROM games_competitor gc
    JOIN competitor_event ce
        ON gc.id = ce.competitor_id
    JOIN event e
        ON ce.event_id = e.id
    JOIN sport s
        ON e.sport_id = s.id
    WHERE gc.age > ?
    GROUP BY s.sport_name
    ORDER BY unique_participations DESC
""", conn, params=(upper_limit,))

show_result(
    "AGE OUTLIERS BY SPORT - UNIQUE PARTICIPATIONS",
    outlier_details.head(15)
)


# ----------------------------------------------------------
# AGE SUMMARY BY SPORT
# ----------------------------------------------------------

age_outlier_summary = pd.read_sql_query("""
    SELECT
        s.sport_name,
        COUNT(DISTINCT gc.id) AS unique_participations,
        MIN(gc.age) AS minimum_age,
        MAX(gc.age) AS maximum_age,
        ROUND(AVG(gc.age), 2) AS average_age
    FROM games_competitor gc
    JOIN competitor_event ce
        ON gc.id = ce.competitor_id
    JOIN event e
        ON ce.event_id = e.id
    JOIN sport s
        ON e.sport_id = s.id
    WHERE gc.age > ?
    GROUP BY s.sport_name
    ORDER BY unique_participations DESC
""", conn, params=(upper_limit,))

show_result("AGE SUMMARY BY SPORT", age_outlier_summary)


# ----------------------------------------------------------
# OLDEST PARTICIPANTS IN SHOOTING AND ART COMPETITIONS
# ----------------------------------------------------------

oldest_participants = pd.read_sql_query("""
    SELECT DISTINCT
        p.full_name,
        p.gender,
        gc.age,
        g.games_year,
        g.games_name,
        s.sport_name
    FROM games_competitor gc
    JOIN person p
        ON gc.person_id = p.id
    JOIN games g
        ON gc.games_id = g.id
    JOIN competitor_event ce
        ON gc.id = ce.competitor_id
    JOIN event e
        ON ce.event_id = e.id
    JOIN sport s
        ON e.sport_id = s.id
    WHERE gc.age > ?
      AND s.sport_name IN ('Shooting', 'Art Competitions')
    ORDER BY gc.age DESC
    LIMIT 20
""", conn, params=(upper_limit,))

show_result(
    "OLDEST PARTICIPANTS - SHOOTING AND ART COMPETITIONS",
    oldest_participants
)


# ----------------------------------------------------------
# OLDEST SHOOTING PARTICIPANTS
# ----------------------------------------------------------

shooting_oldest = pd.read_sql_query("""
    SELECT DISTINCT
        p.full_name,
        p.gender,
        gc.age,
        g.games_year,
        g.games_name,
        s.sport_name
    FROM games_competitor gc
    JOIN person p
        ON gc.person_id = p.id
    JOIN games g
        ON gc.games_id = g.id
    JOIN competitor_event ce
        ON gc.id = ce.competitor_id
    JOIN event e
        ON ce.event_id = e.id
    JOIN sport s
        ON e.sport_id = s.id
    WHERE gc.age > ?
      AND s.sport_name = 'Shooting'
    ORDER BY gc.age DESC
    LIMIT 15
""", conn, params=(upper_limit,))

show_result("OLDEST SHOOTING PARTICIPANTS", shooting_oldest)


# ----------------------------------------------------------
# DUPLICATE ATHLETE AND GAMES COMBINATIONS
# ----------------------------------------------------------

duplicate_participations = games_competitor_df.duplicated(
    subset=['person_id', 'games_id']
).sum()

print("\nDUPLICATE ATHLETE PARTICIPATION CHECK")
print(
    "Duplicate person_id and games_id combinations:",
    duplicate_participations
)


# ----------------------------------------------------------
# FOREIGN KEY NULL CHECK
# ----------------------------------------------------------

print("\nFOREIGN KEY NULL CHECK")
print(
    "Missing person_id:",
    games_competitor_df['person_id'].isnull().sum()
)
print(
    "Missing games_id:",
    games_competitor_df['games_id'].isnull().sum()
)


# ----------------------------------------------------------
# NEGATIVE AGE CHECK
# ----------------------------------------------------------

negative_ages = games_competitor_df[
    games_competitor_df['age'] < 0
]

print("\nNEGATIVE AGE CHECK")
print("Negative age records:", len(negative_ages))


# ----------------------------------------------------------
# PARTICIPANTS BELOW AGE 10
# ----------------------------------------------------------

young_participants = games_competitor_df[
    games_competitor_df['age'] < 10
]

show_result(
    "PARTICIPANTS BELOW AGE 10",
    young_participants.head(20)
)


# ==========================================================
# 5. COMPETITOR_EVENT TABLE - DUPLICATE INVESTIGATION
# ==========================================================

competitor_event_df = load_table('competitor_event')

print("\n" + "=" * 80)
print("COMPETITOR_EVENT - DUPLICATE INVESTIGATION")
print("=" * 80)

print("Total records:", len(competitor_event_df))

# Exact duplicate rows
exact_duplicates = competitor_event_df.duplicated().sum()

print("Exact duplicate rows:", exact_duplicates)


# ----------------------------------------------------------
# TOTAL DISTINCT PARTICIPATION COMBINATIONS
# ----------------------------------------------------------

participation_summary = pd.read_sql_query("""
    SELECT
        COUNT(*) AS total_records,
        COUNT(DISTINCT event_id || '-' || competitor_id)
            AS unique_event_competitor_combinations
    FROM competitor_event
""", conn)

show_result(
    "COMPETITOR_EVENT - PARTICIPATION SUMMARY",
    participation_summary
)


# ----------------------------------------------------------
# COUNT REPEATED GROUPS AND EXTRA OCCURRENCES
# ----------------------------------------------------------

repeated_summary = pd.read_sql_query("""
    SELECT
        COUNT(*) AS repeated_groups,
        SUM(occurrence_count - 1) AS extra_occurrences
    FROM (
        SELECT
            event_id,
            competitor_id,
            COUNT(*) AS occurrence_count
        FROM competitor_event
        GROUP BY event_id, competitor_id
        HAVING COUNT(*) > 1
    )
""", conn)

show_result(
    "REPEATED COMBINATION SUMMARY",
    repeated_summary
)


# ----------------------------------------------------------
# GROUPS WITH DIFFERENT MEDAL IDs
# ----------------------------------------------------------

conflicting_summary = pd.read_sql_query("""
    SELECT
        COUNT(*) AS groups_with_different_medal_ids
    FROM (
        SELECT
            event_id,
            competitor_id
        FROM competitor_event
        GROUP BY event_id, competitor_id
        HAVING COUNT(*) > 1
           AND COUNT(DISTINCT medal_id) > 1
    )
""", conn)

show_result(
    "GROUPS WITH DIFFERENT MEDAL IDs",
    conflicting_summary
)


# ----------------------------------------------------------
# GROUPS WITH THE SAME MEDAL ID
# ----------------------------------------------------------

same_medal_summary = pd.read_sql_query("""
    SELECT
        COUNT(*) AS groups_with_same_medal_id
    FROM (
        SELECT
            event_id,
            competitor_id
        FROM competitor_event
        GROUP BY event_id, competitor_id
        HAVING COUNT(*) > 1
           AND COUNT(DISTINCT medal_id) = 1
    )
""", conn)

show_result(
    "REPEATED GROUPS WITH THE SAME MEDAL ID",
    same_medal_summary
)


# ==========================================================
# CLOSE DATABASE CONNECTION
# ==========================================================

conn.close()

print("\nDatabase connection closed.")
