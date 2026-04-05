import pandas as pd
from Database.DBConnection import get_server_connection

CSV_PATH = "Dataset/Traffic_Violations.csv"
DEFAULT_BATCH_SIZE = 10000
DEDUPLICATION_KEY = "SeqID"

INSERT_QUERY = """
    INSERT INTO traffic_data (
        SeqID, DateOfStop, TimeOfStop, Agency, SubAgency, Description, Location, Latitude, Longitude, Accident, Belts, PersonalInjury, 
        PropertyDamage, Fatal, CommercialLicense, HAZMAT, CommercialVehicle, Alcohol, WorkZone, SearchConducted, SearchDisposition, 
        SearchOutcome, SearchReason, SearchReasonForStop, SearchType, SearchArrestReason, State, VehicleType, Year, Make, Model, Color, 
        ViolationType, Charge, Article, ContributedToAccident, Race, Gender, DriverCity, DriverState, DLState, ArrestType, Geolocation
    )
    VALUES (
        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
    )
"""

def get_csv_dataframe():
    """Read data from CSV and return a DataFrame with SQL-friendly nulls."""
    try:
        df = pd.read_csv(CSV_PATH)

        # Parse DateOfStop from m/d/YYYY string to Python date for MySQL DATE column.
        df["Date Of Stop"] = pd.to_datetime(df["Date Of Stop"], format="%m/%d/%Y", errors="coerce").dt.date
       
        # Cast to object so None is preserved and not coerced back to NaN. MySQL connector expects Python None for SQL NULL values.
        df = df.astype(object)
        return df.where(pd.notna(df), None)
    except Exception as e:
        print(f"Error reading CSV file: {e}")
        return pd.DataFrame()

def remove_duplicate_rows(df):
    print("Checking for duplicate rows based on SeqID...")
    
    if DEDUPLICATION_KEY not in df.columns:
        print(f"Deduplication skipped: column '{DEDUPLICATION_KEY}' not found.")
        return df

    # Remove duplicates based on SeqID, keeping the last occurrence. 
    deduplicated_df = df.drop_duplicates(subset=[DEDUPLICATION_KEY], keep="last")
    removed_count = len(df) - len(deduplicated_df) 

    print(f"Removed {removed_count} duplicate rows based on {DEDUPLICATION_KEY} before batch insert.")

    return deduplicated_df

def remove_invalid_year_rows(df):

    """Keep only rows where Year is within the inclusive range [min_year, max_year]."""

    if "Year" not in df.columns:
        print("Year filter skipped: column 'Year' not found.")
        return df

    min_year = 1960
    max_year = 2025
    
    df["Year"] = df["Year"].apply(lambda x: int(x) if pd.notna(x) else None)
    valid_year_mask = (df["Year"] >= min_year) & (df["Year"] <= max_year)
    filtered_df = df.loc[valid_year_mask].copy()
    removed_count = len(df) - len(filtered_df)

    print(f"Removed {removed_count} rows where Year is outside {min_year}-{max_year} before batch insert.")
    return filtered_df

def remove_invalid_longitude_rows(df):

    """Keep only rows where Longitude is within the inclusive range [min_longitude, max_longitude]."""

    if "Longitude" not in df.columns:
        print("Longitude filter skipped: column 'Longitude' not found.")
        return df

    min_longitude = -125
    max_longitude = -65
    longitude_numeric = pd.to_numeric(df["Longitude"], errors="coerce")
    valid_longitude_mask = longitude_numeric.between(min_longitude, max_longitude, inclusive="both")
    filtered_df = df.loc[valid_longitude_mask].copy()
    removed_count = len(df) - len(filtered_df)

    print(f"Removed {removed_count} rows where Longitude is outside {min_longitude}-{max_longitude} before batch insert.")
    return filtered_df

def normalize_categorical_data(df):
    """Normalize categorical columns in the DataFrame before insert."""

    categorical_columns = ["Description","VehicleType", "Make", "Model", "Color", "ViolationType", "Charge", "Article"]

    for column in categorical_columns:
        if column not in df.columns:
            continue

        normalized = df[column].astype("string").str.strip() # Remove leading/trailing whitespace and convert to string for consistent processing
        if column == "Description":
            normalized = normalized.str.replace("(*)", "", regex=False)
            normalized = normalized.str.replace(r"\s{2,}", " ", regex=True).str.strip() # \s = whitespace, {2,} = 2 or more times
       
        change_mask = normalized.notna() & normalized.ne("") # creates a boolean mask for rows that are non-null and non-empty values for normalization
        normalized_upper = normalized.str.upper() # Standardize to uppercase for consistent capitalization

        normalized_count = int((df.loc[change_mask, column] != normalized_upper.loc[change_mask]).sum())
        df.loc[change_mask, column] = normalized_upper.loc[change_mask] # Update only the rows that have non-null and non-empty values with their normalized uppercase versions
        print(f"Standardized capitalization for {normalized_count} values in column '{column}' before batch insert.")

    return df

def normalize_boolean_data(df):
    """Normalize boolean columns in the DataFrame before insert."""
    
    boolean_columns = [
        "Accident", "Belts", "Personal Injury", "Property Damage", "Fatal", "Commercial License",
        "HAZMAT", "Commercial Vehicle", "Alcohol", "Work Zone", "Search Conducted", "Contributed To Accident"
    ]
    
    for column in boolean_columns:
        if column not in df.columns:
            print(f"Boolean normalization skipped: column '{column}' not found.")
            continue

        col = df[column].astype("string").str.strip().str.lower()
        yes_mask = col.eq("yes")
        no_mask = col.eq("no")

        converted_count = int((yes_mask | no_mask).sum())
        df.loc[yes_mask, column] = True
        df.loc[no_mask, column] = False
        print(f"Converted {converted_count} Yes/No values in '{column}' to true/false before batch insert.")

    return df

def chunk_dataframe(df, batch_size): # Generator function to yield batches of the DataFrame
    for start in range(0, len(df), batch_size):
        yield df.iloc[start : start + batch_size]

def insert_dataframe_to_db(df, batch_size = DEFAULT_BATCH_SIZE):
    conn = None
    cursor = None
    try:
        conn = get_server_connection()
        cursor = conn.cursor()

        total_rows = len(df)
        inserted_rows = 0
        for batch in chunk_dataframe(df, batch_size):
            if(inserted_rows >= 100000):
                break

            rows = [tuple(row) for row in batch.itertuples(index=False, name=None)] # Convert DataFrame batch to list of tuples for executemany. itertuples with index=False and name=None returns tuples of row values without the index or column names, which is ideal for executemany parameterization.
            cursor.executemany(INSERT_QUERY, rows)
            inserted_rows += len(rows)
            conn.commit()
            print(f"Inserted {inserted_rows}/{total_rows} rows...")

        print(f"Traffic data inserted successfully. Total rows: {inserted_rows}")
    except Exception as e:
        print(f"Error inserting data: {e}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def clean_insert_traffic_data():
    """Load traffic data from csv to dataframe, clean the data and insert into MySQL in batches."""

    # Load data from CSV into a DataFrame with SQL-friendly nulls
    df = get_csv_dataframe()
    if df.empty:
        print("No data to insert.")
        return

    # Remove duplicates based on SeqID before inserting
    df = remove_duplicate_rows(df)

    # Remove rows where Year is outside the allowed range
    df = remove_invalid_year_rows(df)

    # Remove rows where Longitude is outside the allowed range
    df = remove_invalid_longitude_rows(df)
    
    # Normalize boolean columns before inserting
    df = normalize_boolean_data(df)

    # Normalize categorical columns before inserting
    df = normalize_categorical_data(df)
    
    # Insert data in batches
    insert_dataframe_to_db(df, batch_size = DEFAULT_BATCH_SIZE)
