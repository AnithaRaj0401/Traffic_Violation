from Database.DBConnection import DB_NAME, get_server_connection

DROP_TABLE_SQL = "DROP TABLE IF EXISTS traffic_data"

CREATE_TABLE_SQL = """
    CREATE TABLE traffic_data (
        SeqID text,
        DateOfStop DATE,
        TimeOfStop text,
        Agency text,
        SubAgency text,
        Description text,
        Location text,
        Latitude text,
        Longitude text,
        Accident BOOLEAN,
        Belts BOOLEAN,
        PersonalInjury BOOLEAN,
        PropertyDamage BOOLEAN,
        Fatal BOOLEAN,
        CommercialLicense BOOLEAN,
        HAZMAT BOOLEAN,
        CommercialVehicle BOOLEAN,
        Alcohol BOOLEAN,
        WorkZone BOOLEAN,
        SearchConducted BOOLEAN,
        SearchDisposition text,
        SearchOutcome text,
        SearchReason text,
        SearchReasonForStop text,
        SearchType text,
        SearchArrestReason text,
        State text,
        VehicleType text,
        Year INT,
        Make text,
        Model text,
        Color text,
        ViolationType text,
        Charge text,
        Article text,
        ContributedToAccident BOOLEAN,
        Race text,
        Gender text,
        DriverCity text,
        DriverState text,
        DLState text,
        ArrestType text,
        Geolocation text
    )
"""

def setup_database_and_tables():
    """Set up the database and tables for traffic data"""
    with get_server_connection(database=None) as connection:
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
            connection.commit()
    print (f"Database '{DB_NAME}' created successfully.")

    with get_server_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(DROP_TABLE_SQL)
            cursor.execute(CREATE_TABLE_SQL)
            connection.commit()
    print("Table created successfully.")