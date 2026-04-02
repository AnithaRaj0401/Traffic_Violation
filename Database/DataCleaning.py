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

def normalize_null_or_empty(column_name, replacement_value):
    """Replace NULL/empty values in a text column with a fixed replacement."""

    query = f"""
        UPDATE traffic_data
        SET {column_name} = '{replacement_value}'
        WHERE {column_name} IS NULL
        OR TRIM({column_name}) = ''
        """
    execute_query(query)
    print(f"{column_name} NULL/empty values replaced with '{replacement_value}'.")

def normalize_geolocation():
    """Replace NULL or empty Geolocation values with 'NA'"""
        
    query = """
        UPDATE traffic_data
        SET Geolocation = NULL
        WHERE Geolocation = '(0.0, 0.0)'
        """
    execute_query(query)
    print("Geolocation '(0.0, 0.0)' values replaced with NULL.")

def data_cleaning():
    """Perform data cleaning operations on the traffic_data table"""
    print("Starting data cleaning process...")

    normalize_null_or_empty("SearchDisposition", "NA")
    normalize_null_or_empty("SearchOutcome", "NA")
    normalize_null_or_empty("SearchReason", "NA")
    normalize_null_or_empty("Gender", "Unknown")

    normalize_geolocation()
    
    print("Data cleaning process completed.")

