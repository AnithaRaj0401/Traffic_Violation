from Database import DB_TableSetup as db_setup
from Database import DataInsert as data_insert
from Database import DataCleaning as data_cleaning

try:
    # Set up the database and tables
    print("Setting up database and tables...")
    db_setup.setup_database_and_tables()
    print("---------------------------------------------")

    # Insert sample data into the traffic_data table
    data_insert.clean_insert_traffic_data()
    print("---------------------------------------------")

    data_cleaning.data_cleaning()
    print("---------------------------------------------")
except Exception as e:
    print(f"Data initialization failed - An error occurred: {e}")