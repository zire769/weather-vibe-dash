import streamlit as st
import pandas as pd
import plotly.express as px
import requests
from datetime import datetime, timedelta

# Page config
st.set_page_config(
    page_title="SkyCast Analytics",
    page_icon="⛅",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Constants
GEOCODING_API_URL = "https://geocoding-api.open-meteo.com/v1/search"
ARCHIVE_API_URL = "https://archive-api.open-meteo.com/v1/archive"

def get_lat_long(city_name):
    """Fetch latitude and longitude for a given city name."""
    try:
        if not city_name:
            return None, None
        params = {"name": city_name, "count": 1, "language": "en", "format": "json"}
        response = requests.get(GEOCODING_API_URL, params=params)
        response.raise_for_status()
        data = response.json()
        if "results" in data and data["results"]:
            result = data["results"][0]
            return result["latitude"], result["longitude"]
        return None, None
    except Exception as e:
        st.error(f"Error fetching location for {city_name}: {e}")
        return None, None

def get_historical_weather(lat, lon, start_date, end_date):
    """Fetch historical daily max temperature."""
    try:
        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": start_date,
            "end_date": end_date,
            "daily": "temperature_2m_max",
            "timezone": "auto"
        }
        response = requests.get(ARCHIVE_API_URL, params=params)
        response.raise_for_status()
        data = response.json()
        
        if "daily" in data:
            df = pd.DataFrame({
                "Date": data["daily"]["time"],
                "Max Temp (°C)": data["daily"]["temperature_2m_max"]
            })
            return df
        return pd.DataFrame()
    except Exception as e:
        st.error(f"Error fetching weather data: {e}")
        return pd.DataFrame()

# Main App UI
st.title("⛅ SkyCast Analytics")
st.markdown("Compare historical temperature data between two cities.")

# Inputs
col1, col2, col3 = st.columns(3)

with col1:
    city_a = st.text_input("City A", value="London")

with col2:
    city_b = st.text_input("City B", value="New York")

with col3:
    end_date_default = datetime.now().date()
    start_date_default = end_date_default - timedelta(days=30)
    date_range = st.date_input(
        "Date Range",
        value=(start_date_default, end_date_default),
        max_value=end_date_default
    )

# Execution
if st.button("Analyze Data", type="primary"):
    if len(date_range) != 2:
        st.warning("Please select a complete date range (Start and End date).")
    else:
        start_date, end_date = date_range

        with st.spinner("Fetching data..."):
            # 1. Get Coordinates
            lat_a, lon_a = get_lat_long(city_a)
            lat_b, lon_b = get_lat_long(city_b)

            if lat_a is not None and lat_b is not None:
                # 2. Get Weather Data
                df_a = get_historical_weather(lat_a, lon_a, start_date, end_date)
                df_b = get_historical_weather(lat_b, lon_b, start_date, end_date)

                if not df_a.empty and not df_b.empty:
                    # 3. Process Data
                    df_a["City"] = city_a
                    df_b["City"] = city_b
                    
                    df_combined = pd.concat([df_a, df_b], ignore_index=True)
                    
                    # 4. Visuals
                    st.divider()
                    
                    # Create tabs using the new st.tabs API (v1.42+ supports this well)
                    tab1, tab2 = st.tabs(["📈 Line Chart", "📄 Data Table"])
                    
                    with tab1:
                        fig = px.line(
                            df_combined, 
                            x="Date", 
                            y="Max Temp (°C)", 
                            color="City",
                            title=f"Max Daily Temperature: {city_a} vs {city_b}",
                            markers=True,
                            template="plotly_white" # Light mode friendly
                        )
                        st.plotly_chart(fig, use_container_width=True)
                    
                    with tab2:
                        st.dataframe(df_combined, use_container_width=True)
                else:
                    st.error("Could not retrieve weather data for one or both cities.")
            else:
                if lat_a is None:
                    st.error(f"Could not find location: {city_a}")
                if lat_b is None:
                    st.error(f"Could not find location: {city_b}")
