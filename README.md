# Traffic Violations Data Analysis

An interactive Exploratory Data Analysis (EDA) web application built with **Streamlit** and **MySQL**. It connects to a local MySQL database, loads a cleaned traffic violations dataset, and presents rich visualizations across multiple analytical dimensions.

---

## Features

| Section | Description |
|---|---|
| **Overview** | Filterable data table of all traffic violation records |
| **1. Most Common Violations** | Top 10 violation types with metrics and descriptive stats |
| **2. Incident Hotspots** | Top locations, coordinate clusters, and an interactive bubble map |
| **3. Demographics vs Violations** | Violation breakdown by Race and Gender (stacked/grouped bar charts) |
| **4. Time Patterns** | Monthly violation frequency by year |
| **5. Vehicle Analysis** | Top vehicle types and makes involved in violations |
| **6. Accidents and Damage** | Incident outcomes: accidents, injuries, property damage, fatalities, HAZMAT, etc. |

---

## Project Structure

```
Traffic_EDA/
├── main.py                        # Streamlit application entry point
├── requirements.txt               # Python dependencies
├── Dataset/
│   └── Traffic_Violations.csv     # Raw source dataset
└── Database/
    ├── DBConnection.py            # MySQL connection configuration
    ├── DB_TableSetup.py           # Database and table creation SQL
    ├── DataCleaning.py            # SQL-based data cleaning routines
    ├── DataInsert.py              # CSV-to-database ingestion
    └── InitialiseTableAndData.py  # One-time setup runner
```

---

## Requirements

- Python 3.9+
- MySQL Server 8.0 (running locally on port `3307` by default)
- MySQL Workbench (optional, for inspection)

### Python Dependencies

```
pandas==2.3.3
streamlit==1.55.0
mysql-connector-python==9.6.0
matplotlib==3.10.8
pydeck
```

Install all dependencies:

```bash
pip install -r requirements.txt
pip install pydeck
```

---

## Database Setup

The app connects to a MySQL database using the following defaults (configurable via environment variables):

| Variable | Default |
|---|---|
| `DB_HOST` | `127.0.0.1` |
| `DB_PORT` | `3307` |
| `DB_USER` | `root` |
| `DB_PASSWORD` | `admin` |
| `DB_NAME` | `traffic_db` |

Override any value by setting the corresponding environment variable before running the app.

### First-Time Initialisation

Run this once to create the database, table, and load the CSV data:

```bash
python -m Database.InitialiseTableAndData
```

This will:
1. Create the `traffic_db` database if it does not exist.
2. Create the `traffic_data` table with all required columns.
3. Load `Dataset/Traffic_Violations.csv` into the table.
4. Apply data cleaning routines (normalize nulls, remove impossible values, etc.).

---

## Running the App

```bash
streamlit run main.py
```

Then open [http://localhost:8501](http://localhost:8501) in your browser.

---

## Dataset

**File:** `Dataset/Traffic_Violations.csv`

Key columns used in the analysis:

| Column | Description |
|---|---|
| `DateOfStop` | Date the stop occurred |
| `TimeOfStop` | Time of the stop |
| `Description` | Violation description |
| `ViolationType` | Category of violation |
| `Location` | Street/road location |
| `Latitude`, `Longitude` | GPS coordinates of the stop |
| `Race`, `Gender` | Driver demographics |
| `VehicleType`, `Make`, `Model` | Vehicle information |
| `Accident`, `Fatal`, `PersonalInjury`, `PropertyDamage` | Outcome flags |
| `Alcohol`, `Belts`, `HAZMAT`, `WorkZone` | Condition flags |

---

## Sidebar Filters (Overview Page)

- **Date range** — filter records by stop date
- **Sub Agency** — filter by issuing sub-agency
- **Vehicle Type** — filter by vehicle category
- **Gender / Race** — demographic filters
- **Violation Type** — filter by violation category
- **Boolean Filter** — show only records where a specific flag (e.g. Accident, Alcohol, HAZMAT) is `Yes`

---

## Author

**AnithaRaj0401** — [anitharaj0401@gmail.com](mailto:anitharaj0401@gmail.com)
