from Database.DBConnection import get_server_connection

def execute_query(query):
    """Helper function to execute a given SQL query."""
    conn = None
    cursor = None
    try:
        conn = get_server_connection()
        cursor = conn.cursor()
        cursor.execute(query)
        conn.commit()
    except Exception as e:
        print(f"Error executing query: {e}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def remove_impossible_year():
    """Delete rows with impossible Year values"""
        
    query = """
        DELETE FROM traffic_data
        WHERE Year < 1960 OR Year > 2025
        """
    execute_query(query)
    print("Rows with impossible Year values deleted.")

def normalize_search_disposition():
    """Replace NULL or empty SearchDisposition values with 'NA'"""
        
    query = """
        UPDATE traffic_data
        SET SearchDisposition = 'NA'
        WHERE SearchDisposition IS NULL
        OR TRIM(SearchDisposition) = ''
        """
    execute_query(query)
    print("SearchDisposition NULL/empty values replaced with 'NA'.")

def normalize_search_outcome():
    """Replace NULL or empty SearchOutcome values with 'NA'"""
 
    query = """
        UPDATE traffic_data
        SET SearchOutcome = 'NA'
        WHERE SearchOutcome IS NULL
        OR TRIM(SearchOutcome) = ''
        """
    execute_query(query)
    print("SearchOutcome NULL/empty values replaced with 'NA'.")
  
def normalize_search_reason():
    """Replace NULL or empty SearchReason values with 'NA'"""
        
    query = """
        UPDATE traffic_data
        SET SearchReason = 'NA'
        WHERE SearchReason IS NULL
        OR TRIM(SearchReason) = ''
        """
    execute_query(query)
    print("SearchReason NULL/empty values replaced with 'NA'.")

def normalize_gender():
    """Replace NULL or empty Gender values with 'NA'"""
        
    query = """
        UPDATE traffic_data
        SET Gender = 'Unknown'
        WHERE Gender IS NULL
        OR TRIM(Gender) = ''
        """
    execute_query(query)
    print("Gender NULL/empty values replaced with 'Unknown'.")

def normalize_geolocation():
    """Replace NULL or empty Geolocation values with 'NA'"""
        
    query = """
        UPDATE traffic_data
        SET Geolocation = NULL
        WHERE Geolocation = '(0.0, 0.0)'
        """
    execute_query(query)
    print("Geolocation '(0.0, 0.0)' values replaced with NULL.")

def normalize_categorical_data():
    """Standardize capitalization to uppercase."""

    categorical_columns = ["VehicleType", "Make", "Model", "Color", "ViolationType", "Charge", "Article"]
    for column in categorical_columns:
        query = f"""
            UPDATE traffic_data
            SET {column} = UPPER(TRIM({column}))
            WHERE {column} IS NOT NULL
            AND TRIM({column}) <> ''
            """
        execute_query(query)

        print(f"{column} capitalization standardized.")

def data_cleaning():
    """Perform data cleaning operations on the traffic_data table"""
    print("Starting data cleaning process...")

    # remove_impossible_year()
    # keep_top_500k_by_latest_date()

    normalize_search_disposition()
    normalize_search_outcome()
    normalize_search_reason()
    normalize_gender()
    normalize_geolocation()
    # normalize_categorical_data()
    
    print("Data cleaning process completed.")

