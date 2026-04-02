import pandas as pd
import streamlit as st
from Database.DBConnection import get_server_connection
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import pydeck as pdk
import datetime
import seaborn as sns


sns.set_context("poster")
sns.set_style("darkgrid")

st.set_page_config(
    page_title = "Traffic Violations Data Analysis",
    layout = "wide",
    initial_sidebar_state = "expanded"
)

st.markdown("""
     <style>
        .block-container {
            padding-top: 1rem;
        }

        section[data-testid="stSidebar"] h1 {
            margin-top: 0rem;
            padding-top: 0rem;
        }

        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] .stSelectbox label,
        section[data-testid="stSidebar"] .stDateInput label,
        section[data-testid="stSidebar"] p {
            font-size: 0.85rem;
        }

        section[data-testid="stSidebar"] .stCheckbox span,
        section[data-testid="stSidebar"] .stSelectbox div,
        section[data-testid="stSidebar"] .stDateInput div {
            font-size: 0.85rem;
        }
     </style>
""", unsafe_allow_html=True)

st.title("Traffic Violations Data Analysis")
st.write("""
This application provides an analysis of traffic violations data. It includes data cleaning, normalization, and visualization of key insights from the dataset. The data is stored in a MySQL database, and this app connects to the database to retrieve and display the information.
""")

AXIS_LABEL_FONT_SIZE = 6
AXIS_TICK_FONT_SIZE = 10
Y_AXIS_TICK_COUNT = 8
TITLE_FONT_SIZE = 13
LEGEND_FONT_SIZE = 8

def fetch_data(query, params=None):
    """Fetch data from the database based on the provided SQL query"""
    conn = None
    try:
        conn = get_server_connection()
        if conn is None:
            return pd.DataFrame()

        df = pd.read_sql_query(query, conn, params=params)
        return df
    except Exception as error:
        st.error(f"Query execution failed: {error}")
        return pd.DataFrame()
    finally:
        if conn is not None:
            conn.close()

def get_dropdown_options(column):
    """Fetch distinct {column} values for sidebar filter."""
    query = f"""
        SELECT DISTINCT {column}
        FROM traffic_data
        WHERE {column} IS NOT NULL
          AND TRIM({column}) <> ''
        ORDER BY {column}
    """
    df = fetch_data(query)
    if df.empty:
        return []

    return df[column].tolist()

def format_boolean_columns_for_display(df):
    """Return a copy of the DataFrame with boolean-like values shown as Yes/No."""
    boolean_columns = [
        "Accident", "Belts", "PersonalInjury", "PropertyDamage", "Fatal",
        "CommercialLicense", "HAZMAT", "CommercialVehicle", "Alcohol", "WorkZone",
        "SearchConducted", "ContributedToAccident"
    ]

    if df.empty:
        return df

    display_df = df.copy()
    yes_no_map = {True: "Yes", False: "No", 1: "Yes", 0: "No", "1": "Yes", "0": "No"}

    for column in boolean_columns:
        if column in display_df.columns:
            display_df[column] = display_df[column].map(yes_no_map).fillna(display_df[column])

    return display_df

def coerce_boolean_series(series):
    """Convert mixed boolean-like values to pandas boolean dtype."""
    normalized = series.astype("string").str.strip().str.lower()
    return normalized.map({
        "true": True,
        "false": False,
        "1": True,
        "0": False,
        "yes": True,
        "no": False,
    }).astype("boolean")

def get_traffic_data_and_prepare_visualization_dataframe():
    """Prepare derived fields used in the visualization analyses."""
    query = """
        SELECT * FROM traffic_data
    """
    df = fetch_data(query)
    if df.empty:
        return df

    if "DateOfStop" in df.columns:
        df["DateOfStop"] = pd.to_datetime(df["DateOfStop"], errors="coerce")
        df["StopYear"] = df["DateOfStop"].dt.year
        df["StopMonth"] = df["DateOfStop"].dt.month_name()

    month_order = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    ]

    if "StopMonth" in df.columns:
        df["StopMonth"] = pd.Categorical(df["StopMonth"], categories=month_order, ordered=True)

    if "Latitude" in df.columns and "Longitude" in df.columns:
        df["Latitude"] = pd.to_numeric(df["Latitude"], errors="coerce")
        df["Longitude"] = pd.to_numeric(df["Longitude"], errors="coerce")
        df["CoordinateCluster"] = (
            df["Latitude"].round(3).astype("string") + ", " +
            df["Longitude"].round(3).astype("string")
        )

    boolean_columns = [
        "Accident", "Belts", "Personal Injury", "Property Damage", "Fatal", "Commercial License",
        "HAZMAT", "Commercial Vehicle", "Alcohol", "Work Zone", "Search Conducted", "Contributed To Accident"
    ]    
    
    for column in boolean_columns:
        if column in df.columns:
            df[column] = coerce_boolean_series(df[column])

    return df

def prepare_geospatial_dataframe(df, violation_source):
    """Return cleaned geographic points ready for map rendering."""
    if df.empty or "Latitude" not in df.columns or "Longitude" not in df.columns:
        return pd.DataFrame()

    geo_df = df.copy()
    geo_df["Latitude"] = pd.to_numeric(geo_df["Latitude"], errors="coerce").round(3)
    geo_df["Longitude"] = pd.to_numeric(geo_df["Longitude"], errors="coerce").round(3)
    geo_df = geo_df.dropna(subset=["Latitude", "Longitude"])

    if geo_df.empty:
        return geo_df

    geo_df["TooltipLocation"] = geo_df["Location"].fillna("Unknown").astype(str)
    geo_df["TooltipViolation"] = geo_df["Description"].fillna("Unknown").astype(str)
   
    return geo_df

def plot_series(series, title, xlabel, ylabel, horizontal = False, color = "#4C78A8", tickFontSize=AXIS_TICK_FONT_SIZE):
    """Render a simple matplotlib bar chart for a pandas Series."""
    fig, ax = plt.subplots(figsize=(10, 4.5))

    if horizontal:
        ax.barh(series.index.astype(str), series.values, color=color)
        ax.tick_params(axis="y", labelsize=tickFontSize)
        ax.tick_params(axis="x", labelsize=tickFontSize)
    else:
        ax.bar(series.index.astype(str), series.values, color=color)
        ax.tick_params(axis="x", rotation=45, labelsize=tickFontSize)
        ax.tick_params(axis="y", labelsize=tickFontSize)
        for label in ax.get_xticklabels():
            label.set_horizontalalignment("center")
    ax.set_title(title, fontsize=TITLE_FONT_SIZE)
    ax.set_xlabel(xlabel, fontsize=AXIS_LABEL_FONT_SIZE)
    ax.set_ylabel(ylabel, fontsize=AXIS_LABEL_FONT_SIZE)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

def render_frequency_descriptive_stats(series, category_label):
    """Render concise descriptive statistics for a frequency Series."""
    if series.empty:
        return

    total_observations = int(series.sum())
    top_category = str(series.idxmax())
    top_count = int(series.max())
    top_share = (top_count / total_observations * 100) if total_observations else 0
    std_value = float(series.std(ddof=0)) if len(series) > 1 else 0.0

    summary_df = pd.DataFrame([
        {"Metric": "Unique Categories", "Value": int(series.shape[0])},
        {"Metric": "Total Observations", "Value": total_observations},
        {"Metric": "Mean Count", "Value": round(float(series.mean()), 2)},
        {"Metric": "Median Count", "Value": round(float(series.median()), 2)},
        {"Metric": "Std Dev", "Value": round(std_value, 2)},
        {"Metric": "Min Count", "Value": int(series.min())},
        {"Metric": "Max Count", "Value": top_count},
        {"Metric": f"Top {category_label}", "Value": top_category},
        {"Metric": "Top Category Share (%)", "Value": round(top_share, 2)},
    ])

    with st.expander(f"Descriptive statistics: {category_label}", expanded=False):
        st.dataframe(summary_df)

# Sidebar for navigation
st.sidebar.title("Navigation")
options = ["Overview", "Visualizations"]
selection = st.sidebar.radio("Go to", options)

if selection == "Overview":
    st.header("Overview - Traffic Violation Data")
    st.sidebar.subheader("Filters")
    
    # Date range filter - DateOfStop
    today = datetime.date.today()
    default_start = today.replace(year=today.year - 3)
    default_end = today
    start_date = st.sidebar.date_input("From Date", value = default_start, max_value = today)
    end_date = st.sidebar.date_input("To Date", value = default_end, max_value = today)

    # Dropdown filters
    selected_subAgency = st.sidebar.selectbox("Sub Agency", ["All"] + get_dropdown_options("SubAgency"))
    selected_gender = st.sidebar.selectbox("Gender", ["All"] + get_dropdown_options("Gender"))
    selected_race = st.sidebar.selectbox("Race", ["All"] + get_dropdown_options("Race"))
    selected_vehicleType = st.sidebar.selectbox("Vehicle Type", ["All"] + get_dropdown_options("VehicleType"))
    selected_violationType = st.sidebar.selectbox("Violation Type", ["All"] + get_dropdown_options("ViolationType"))

    # Boolean column filters
    boolean_filter_columns = {
        "Accident": "Accident",
        "Belts": "Belts",
        "Personal Injury": "PersonalInjury",
        "Property Damage": "PropertyDamage",
        "Fatal": "Fatal",
        "Commercial License": "CommercialLicense",
        "HAZMAT": "HAZMAT",
        "Commercial Vehicle": "CommercialVehicle",
        "Alcohol": "Alcohol",
        "Work Zone": "WorkZone",
    }
    selected_boolean_filter = st.sidebar.selectbox(
        "Boolean Filter (Yes only)",
        ["All"] + list(boolean_filter_columns.keys()),
        index=0,
        key="filter_boolean_column"
    )

    # Fetching dataset overview with optional filters
    where_clauses = []
    query_params = []

    if start_date and end_date:
        where_clauses.append("DateOfStop BETWEEN %s AND %s")
        query_params.extend([start_date, end_date])

    if selected_subAgency != "All":
        where_clauses.append("SubAgency = %s")
        query_params.append(selected_subAgency)

    if selected_gender != "All":
        where_clauses.append("Gender = %s")
        query_params.append(selected_gender)

    if selected_race != "All":
        where_clauses.append("Race = %s")
        query_params.append(selected_race)

    if selected_vehicleType != "All":
        where_clauses.append("VehicleType = %s")
        query_params.append(selected_vehicleType)

    if selected_violationType != "All":
        where_clauses.append("ViolationType = %s")
        query_params.append(selected_violationType)

    if selected_boolean_filter != "All":
        where_clauses.append(f"{boolean_filter_columns[selected_boolean_filter]} = TRUE")

    where_sql = f" WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    query = f"""
        SELECT *
        FROM traffic_data
        {where_sql}
        ORDER BY DateOfStop DESC
    """
    df = fetch_data(query, params=query_params)
    total_records = len(df)
    display_df = format_boolean_columns_for_display(df)

    st.write(f"Total number of traffic violation records: **{total_records}**")
    st.dataframe(display_df)
elif selection == "Visualizations":
    st.sidebar.subheader("Visualization Options")
    visualization_sections = [
        "0. General Overview",
        "1. Most Common Violations",
        "2. Incident Hotspots",
        "3. Demographics vs Violations",
        "4. Time Patterns",
        "5. Vehicle Analysis",
        "6. Accidents and Damage",
    ]

    selected_section = st.sidebar.radio("Select analysis", visualization_sections)

    df = get_traffic_data_and_prepare_visualization_dataframe()
    
    if df.empty:
        st.warning("No data available for visualization.")
        st.stop()

    total_records = len(df)
    violation_source = "Description" if "Description" in df.columns else "ViolationType"
    
    if selected_section == "0. General Overview":
        st.header("0. General Overview")
        st.write("This section provides a general overview of the traffic violations dataset, including key metrics and distributions.")
        
        metric_col1, metric_col2, metric_col3 = st.columns(3)
        metric_col1.metric("Total Records", f"{total_records:,}")
        metric_col2.metric("Unique Violation Types", f"{df['ViolationType'].nunique()}")
        metric_col3.metric("Unique Locations", f"{df['Location'].nunique()}" if "Location" in df.columns else "N/A")

        plt.figure(figsize=(15, 15))
        plt.suptitle('Univariate Analysis of Numerical Features', fontsize=20, fontweight='bold', alpha=0.8, y=1.)

        for i, feature in enumerate(['Latitude', 'Longitude', 'StopYear']):
            plt.subplot(2, 2, i + 1)
            sns.histplot(df[feature].dropna(), kde=True, color="#4C78A8")
            plt.title(feature, fontsize=TITLE_FONT_SIZE)
            plt.xlabel("")
            plt.ylabel("")
            plt.gca().yaxis.set_major_locator(MaxNLocator(nbins=Y_AXIS_TICK_COUNT, integer=True))
            plt.tick_params(axis="x", labelsize=AXIS_TICK_FONT_SIZE)
            plt.tick_params(axis="y", labelsize=AXIS_TICK_FONT_SIZE)
        st.pyplot(plt)
        plt.close()

        plt.figure(figsize=(20, 20))
        plt.suptitle('Categorical Feature Distribution (Top 10 Categories)', fontsize=18, fontweight='bold', alpha=0.8, y=1.02)

        for i, feature in enumerate(['Gender', 'Race', 'SubAgency', 'VehicleType', 'Make', 'Model']):
            if feature not in df.columns:
                continue

            series = df[feature].dropna().astype(str).str.strip()
            series = series[series.ne("")]
            if series.empty:
                continue

            top_categories = series.value_counts().head(10).index

            plt.subplot(3, 2, i + 1)
            sns.countplot(x=series, order=top_categories, color="#4C78A8")
            plt.title(feature, fontsize=TITLE_FONT_SIZE)
            plt.xlabel("")
            plt.ylabel("Count")
            plt.gca().yaxis.set_major_locator(MaxNLocator(nbins=Y_AXIS_TICK_COUNT, integer=True))
            plt.xticks(rotation=45, ha="right", fontsize=AXIS_TICK_FONT_SIZE)
            plt.yticks(fontsize=AXIS_TICK_FONT_SIZE)

        plt.tight_layout()
        st.pyplot(plt)
        plt.close()

    if selected_section == "1. Most Common Violations":
        """Render structured analytical views for the traffic dataset."""
        st.header("1. Most Common Violations - Structured Analysis")
    
        total_records = len(df)
        accidents = int(df["Accident"].eq(True).sum()) if "Accident" in df.columns else 0
        accident_pct = (accidents / total_records * 100) if total_records > 0 else 0
        injuries = int(df["PersonalInjury"].eq(True).sum()) if "PersonalInjury" in df.columns else 0
        injury_pct = (injuries / total_records * 100) if total_records > 0 else 0
        damage = int(df["PropertyDamage"].eq(True).sum()) if "PropertyDamage" in df.columns else 0
        damage_pct = (damage / total_records * 100) if total_records > 0 else 0
        workzone = int(df["WorkZone"].eq(True).sum()) if "WorkZone" in df.columns else 0
        workzone_pct = (workzone / total_records * 100) if total_records > 0 else 0
         
        metric_col1, metric_col2, metric_col3, metric_col4, metric_col5 = st.columns(5)
        metric_col1.metric("Total Records", f"{total_records:,}")
        metric_col2.metric("Violations with Accidents", f"{accidents:,}", f"{accident_pct:.1f}%")
        metric_col3.metric("Personal Injuries", f"{injuries:,}", f"{injury_pct:.1f}%")
        metric_col4.metric("Property Damage", f"{damage:,}", f"{damage_pct:.1f}%")
        metric_col5.metric("Work Zone Incidents", f"{workzone:,}", f"{workzone_pct:.1f}%")
        
        common_violations = df["ViolationType"].dropna().astype(str).str.strip()
        common_violations = common_violations[common_violations.ne("")].value_counts().head(10)
        if not common_violations.empty:
            st.dataframe(common_violations.rename_axis("Violation").reset_index(name="Count"))
            plot_series(common_violations.sort_values(), "Top 10 Violations", "Count", "Violation", horizontal = False, tickFontSize = 6)
            render_frequency_descriptive_stats(common_violations, "Violation")

        violation_type_options = sorted(
            df["ViolationType"].dropna().astype(str).str.strip().loc[lambda values: values.ne("")].unique().tolist()
        )
        selected_violation_type = st.selectbox(
            "Filter descriptions by violation type",
            ["All"] + violation_type_options,
            key="description_violation_type_filter"
        )

        filtered_description_df = df.copy()
        if selected_violation_type != "All":
            filtered_description_df = filtered_description_df[
                filtered_description_df["ViolationType"].astype(str).str.strip() == selected_violation_type
            ]

        description_counts = filtered_description_df["Description"].dropna().astype(str).str.strip()
        description_counts = description_counts[description_counts.ne("")].value_counts().head(10)

        st.caption(
            f"Top descriptions for {selected_violation_type}" if selected_violation_type != "All"
            else "Top descriptions across all violation types"
        )

        if not description_counts.empty:
            st.dataframe(description_counts.rename_axis("Description").reset_index(name="Count"))
            plot_series(
                description_counts.sort_values(),
                f"Top 10 Descriptions - {selected_violation_type}" if selected_violation_type != "All" else "Top 10 Descriptions",
                "Count",
                "Description",
                horizontal=True,
                tickFontSize=6,
                color="#72B7B2"
            )
            render_frequency_descriptive_stats(description_counts, "Description")
        else:
            st.info("No descriptions available for the selected violation type.")
            
    elif selected_section == "2. Incident Hotspots":
        st.subheader("2. Incident Hotspots")
        st.write("Analyzing the most common locations and coordinate clusters for high traffic incidents.")

        top_locations = pd.Series(dtype="int64")
        if "Location" in df.columns:
            top_locations = df["Location"].dropna().astype(str).str.strip()
            top_locations = top_locations[top_locations.ne("")].value_counts().head(10)

        top_coordinate_clusters = pd.Series(dtype="int64")
        if "CoordinateCluster" in df.columns:
            top_coordinate_clusters = df["CoordinateCluster"].dropna()
            top_coordinate_clusters = top_coordinate_clusters[top_coordinate_clusters.str.contains(",", na=False)].value_counts().head(10)

        hotspot_col1, hotspot_col2 = st.columns(2)
        with hotspot_col1:
            if not top_locations.empty:
                st.caption("Top locations by incident count")
                st.dataframe(top_locations.rename_axis("Location").reset_index(name="Count"))
                plot_series(top_locations.sort_values(), "Top Incident Locations", "Count", "Location", horizontal=True, color="#F58518")
                render_frequency_descriptive_stats(top_locations, "Location")

        with hotspot_col2:
            if not top_coordinate_clusters.empty:
                st.caption("Top rounded coordinate clusters")
                st.dataframe(top_coordinate_clusters.rename_axis("Coordinates").reset_index(name="Count"))
                plot_series(top_coordinate_clusters.sort_values(), "Top Coordinate Clusters", "Count", "Coordinates", horizontal=True, color="#54A24B")
                render_frequency_descriptive_stats(top_coordinate_clusters, "Coordinate Cluster")

        st.markdown("### Incident Hotspot Bubble Map")
        geo_df = prepare_geospatial_dataframe(df, "Description")

        if geo_df.empty:
            st.info("No valid latitude/longitude data available for incident hotspot map.")
        else:
            bubble_df = (
                geo_df.groupby(["Latitude", "Longitude"], as_index=False)
                .agg(
                    Count=("Latitude", "size"),
                    TooltipLocation=("TooltipLocation", lambda values: values.mode().iloc[0] if not values.mode().empty else "Unknown"),
                    TooltipViolation=("TooltipViolation", lambda values: values.mode().iloc[0] if not values.mode().empty else "Unknown"),
                )
            )

            bubble_df = bubble_df.nlargest(1500, "Count")

            center_lat = float(geo_df["Latitude"].mean())
            center_lon = float(geo_df["Longitude"].mean())
            max_count = int(bubble_df["Count"].max()) if not bubble_df.empty else 1
            if max_count < 1:
                max_count = 1
            bubble_df["Radius"] = (bubble_df["Count"] / max_count * 300).clip(lower=40)

            view_state = pdk.ViewState(
                latitude=center_lat,
                longitude=center_lon,
                zoom=9,
                pitch=35,
            )

            bubble_layer = pdk.Layer(
                "ScatterplotLayer",
                data=bubble_df,
                get_position="[Longitude, Latitude]",
                get_radius="Radius",
                radius_min_pixels=3,
                radius_max_pixels=35,
                get_fill_color=[21, 101, 192, 150],
                pickable=True,
                stroked=True,
                get_line_color=[13, 71, 161, 210],
                line_width_min_pixels=1,
            )

            tooltip = {
                "html": "<b>Incidents:</b> {Count}<br/><b>Location:</b> {TooltipLocation}<br/><b>Typical Violation:</b> {TooltipViolation}",
                "style": {"backgroundColor": "#1F2937", "color": "white"},
            }

            st.caption("Bubble size represents incident concentration per rounded coordinate cluster.")
            st.pydeck_chart(
                pdk.Deck(
                    map_style="mapbox://styles/mapbox/light-v11",
                    initial_view_state=view_state,
                    layers=[bubble_layer],
                    tooltip=tooltip,
                ),
                use_container_width=True,
            )

    elif selected_section == "3. Demographics vs Violations":
        st.subheader("3. Demographics and Violation Types")
        for demographic_column in ["Race", "Gender"]:
            if demographic_column not in df.columns or "Description" not in df.columns:
                continue

            demographic_results = []
            demographic_df = df[[demographic_column, "Description"]].dropna().copy()
            demographic_df[demographic_column] = demographic_df[demographic_column].astype(str).str.strip()
            demographic_df["Description"] = demographic_df["Description"].astype(str).str.strip()
            demographic_df = demographic_df[
                demographic_df[demographic_column].ne("") & demographic_df["Description"].ne("")
            ]

            if demographic_df.empty:
                continue

            top_demographics = demographic_df[demographic_column].value_counts().head(5).index
            top_violations = demographic_df["Description"].value_counts().head(5).index
            filtered_demo_df = demographic_df[
                demographic_df[demographic_column].isin(top_demographics) &
                demographic_df["Description"].isin(top_violations)
            ]

            dominant_violations = (
                demographic_df.groupby(demographic_column)["Description"]
                .agg(lambda values: values.value_counts().index[0])
                .reset_index(name="MostCommonViolation")
            )
            dominant_counts = (
                demographic_df.groupby(demographic_column)["Description"]
                .agg(lambda values: int(values.value_counts().iloc[0]))
                .reset_index(name="Count")
            )
            demographic_results.append(dominant_violations.merge(dominant_counts, on=demographic_column))

            isStack=False
            if(demographic_column == "Gender"):
                isStack=True
            if not filtered_demo_df.empty:
                pivot = pd.crosstab(filtered_demo_df[demographic_column], filtered_demo_df["Description"])
                fig, ax = plt.subplots(figsize=(10, 4.5))
                pivot.plot(kind="bar", stacked=isStack, ax=ax, colormap="tab20")
                ax.set_title(f"Top Violation Types by {demographic_column}")
                ax.set_xlabel(demographic_column)
                ax.set_ylabel("Count")
                ax.tick_params(axis="x", rotation=0)
                ax.legend(fontsize=LEGEND_FONT_SIZE)
                fig.tight_layout()
                st.pyplot(fig)
                plt.close(fig)

            for result in demographic_results:
                st.dataframe(result)
   
    elif selected_section == "4. Time Patterns":
        st.subheader("4. Violation Frequency by Time")

        # Year filter for Time Patterns
        col_year_filter = st.columns(2)
        with col_year_filter[0]:
            available_years = sorted(df["StopYear"].dropna().unique())
            selected_year = st.selectbox(
                "Select Year",
                [int(year) for year in available_years if pd.notna(year)],
                index=0
            )
        
        # Filter data based on selected year
        if selected_year == "All Years":
            filtered_df = df
            st.caption("Counts by month (all years)")
        else:
            filtered_df = df[df["StopYear"] == selected_year]
            st.caption(f"Counts by month ({selected_year})")
        
        if "StopMonth" in filtered_df.columns:
            month_counts = filtered_df["StopMonth"].value_counts().sort_index()
            month_counts = month_counts[month_counts > 0]
            if not month_counts.empty:
                plot_series(month_counts, f"Violations by Month - {selected_year if selected_year != 'All Years' else 'All Years'}", "Month", "Count", color="#B279A2")
                render_frequency_descriptive_stats(month_counts, "Month")

    elif selected_section == "5. Vehicle Analysis":
        st.subheader("5. Vehicle Types Most Often Involved")
        vehicle_type_counts = pd.Series(dtype="int64")
        if "VehicleType" in df.columns:
            vehicle_type_counts = df["VehicleType"].dropna().astype(str).str.strip()
            vehicle_type_counts = vehicle_type_counts[vehicle_type_counts.ne("")].value_counts().head(10)

        vehicle_make_counts = pd.Series(dtype="int64")
        if "Make" in df.columns:
            vehicle_make_counts = df["Make"].dropna().astype(str).str.strip()
            vehicle_make_counts = vehicle_make_counts[vehicle_make_counts.ne("")].value_counts().head(10)

        vehicle_col1, vehicle_col2 = st.columns(2)
        with vehicle_col1:
            if not vehicle_type_counts.empty:
                st.dataframe(vehicle_type_counts.rename_axis("VehicleType").reset_index(name="Count"))
                plot_series(vehicle_type_counts.sort_values(), "Top Vehicle Types", "Count", "Vehicle Type", horizontal=True, color="#4C78A8")
                render_frequency_descriptive_stats(vehicle_type_counts, "Vehicle Type")

        with vehicle_col2:
            if not vehicle_make_counts.empty:
                st.dataframe(vehicle_make_counts.rename_axis("Make").reset_index(name="Count"))
                plot_series(vehicle_make_counts.sort_values(), "Top Vehicle Makes", "Count", "Make", horizontal=True, color="#9D755D")
                render_frequency_descriptive_stats(vehicle_make_counts, "Make")

    elif selected_section == "6. Accidents and Damage":
        st.subheader("6. Accidents, Injuries, and Vehicle Damage")
        incident_summary = []
        
        for column, label in [
            ("Accident", "Accidents"),
            ("PersonalInjury", "Personal Injuries"),
            ("PropertyDamage", "Property Damage"),
            ("Fatal", "Fatal Incidents"),
            ("Alcohol", "Alcohol Involvement"),
            ("Belts", "Belts"),
            ("HAZMAT", "HAZMAT"),
            ("Work Zone", "Work Zone Incidents"),
            ("CommercialVehicle", "Commercial Vehicle"),
        ]:
            if column in df.columns:
                count = int(df[column].eq(True).sum())
                rate = (count / total_records) * 100 if total_records else 0
                incident_summary.append({"Metric": label, "Count": count, "Rate (%)": round(rate, 2)})

        if incident_summary:
            incident_df = pd.DataFrame(incident_summary)
            st.dataframe(incident_df)
            incident_series = incident_df.set_index("Metric")["Count"]
            plot_series(incident_series, "Incident Outcomes", "Metric", "Count", color="#FF9DA6")
            render_frequency_descriptive_stats(incident_series, "Incident Outcomes")