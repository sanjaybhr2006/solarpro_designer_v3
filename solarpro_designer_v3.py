import streamlit as st
import pandas as pd
import requests
import math
from datetime import datetime, timedelta
from geopy.geocoders import Nominatim

# ----------------------------
# APP CONFIG
# ----------------------------
st.set_page_config(page_title="SolarPro Designer | LeleOrganics", page_icon="🌿", layout="wide")

# ----------------------------
# SIDEBAR (BRANDING + NAV)
# ----------------------------
with st.sidebar:
    st.image("LOLOGO-Transparent.png", width=180)  # <-- replace with your logo URL or local path
    st.markdown("""
    ###
    *Empowering Green Energy with Smart Design.*
    ---
    - 🏡 Rooftop & Ground-Mounted Systems  
    - ⚙️ Auto Sizing & Cost Estimation  
    - 📊 Real-time Solar Data  
    - ☁️ Cloud-ready SaaS Platform
    ---
    """)
    st.info("💰 **Premium Plan: ₹99/month** — Get full export & report access!")
    st.markdown("For support: [📧 info@leleorganics.com](mailto:info@leleorganics.com)")

# ----------------------------
# PAGE TITLE
# ----------------------------
st.title("⚡ SolarPro Designer — *by LeleOrganics*")
st.caption("Design accurate solar PV systems in minutes using live solar radiation data.")

tabs = st.tabs(["1️⃣ Design Inputs", "2️⃣ System Output", "3️⃣ Cost Estimation & Reports"])

# ----------------------------
# TAB 1: DESIGN INPUTS
# ----------------------------
with tabs[0]:
    st.subheader("📍 Project Inputs")

    col1, col2, col3 = st.columns(3)
    city = col1.text_input("City Name", "Bhubaneswar")
    daily_consumption = col2.number_input("Daily Consumption (kWh/day)", 5.0)
    backup_hours = col3.number_input("Backup Hours (0 for grid-tied)", 0.0)

    st.divider()
    col4, col5 = st.columns(2)
    tilt_angle = col4.number_input("Tilt Angle (°)", 20)
    azimuth_angle = col5.number_input("Azimuth Angle (°)", 180)

    st.subheader("⚙️ System Losses")
    losses = st.slider("Additional Losses (%)", 5, 30, 15)

    if st.button("🚀 Calculate System Design"):
        geolocator = Nominatim(user_agent="solarpro_app")
        location = geolocator.geocode(city)
        if not location:
            st.error("❌ City not found. Try again.")
        else:
            lat, lon = location.latitude, location.longitude
            st.success(f"📍 {city.title()} located at (Lat: {lat:.2f}, Lon: {lon:.2f})")

            # Fetch Solar Data (30-day avg)
            today = datetime.now()
            start_date = (today - timedelta(days=30)).strftime("%Y-%m-%d")
            end_date = today.strftime("%Y-%m-%d")

            url = (
                f"https://archive-api.open-meteo.com/v1/archive?"
                f"latitude={lat}&longitude={lon}"
                f"&start_date={start_date}&end_date={end_date}"
                f"&daily=shortwave_radiation_sum&timezone=auto"
            )

            try:
                data = requests.get(url, timeout=30).json()
                if "daily" in data and "shortwave_radiation_sum" in data["daily"]:
                    raw_values = data["daily"]["shortwave_radiation_sum"]
                    avg_radiation_mj = sum(raw_values) / len(raw_values)
                    avg_radiation = avg_radiation_mj * 0.2778  # MJ → kWh

                    st.session_state["avg_radiation"] = avg_radiation
                    st.session_state["inputs"] = {
                        "city": city,
                        "daily_consumption": daily_consumption,
                        "backup_hours": backup_hours,
                        "tilt_angle": tilt_angle,
                        "azimuth_angle": azimuth_angle,
                        "losses": losses,
                        "lat": lat,
                        "lon": lon,
                    }

                    st.success(f"☀️ **Avg Solar Radiation:** {avg_radiation:.2f} kWh/m²/day")
                else:
                    st.error("⚠️ Solar data unavailable for this location.")
            except Exception as e:
                st.error(f"API Error: {e}")

# ----------------------------
# TAB 2: SYSTEM OUTPUT
# ----------------------------
with tabs[1]:
    st.subheader("⚙️ System Sizing Results")

    if "inputs" not in st.session_state:
        st.warning("Please complete design inputs first.")
    else:
        inputs = st.session_state["inputs"]
        avg_radiation = st.session_state["avg_radiation"]

        # Performance Ratio
        temp_loss = 0.96
        inverter_loss = 0.95
        wiring_loss = 0.98
        dust_loss = 0.97
        mismatch_loss = 0.98
        additional_losses = (1 - inputs["losses"] / 100)
        PR = temp_loss * inverter_loss * wiring_loss * dust_loss * mismatch_loss * additional_losses

        system_kw = inputs["daily_consumption"] / (avg_radiation * PR)
        module_watt = 550
        num_panels = math.ceil((system_kw * 1000) / module_watt)
        inverter_size = system_kw * 1.1

        st.metric("Required PV Capacity (kWp)", f"{system_kw:.2f}")
        st.metric("No. of 550W Panels", num_panels)
        st.metric("Recommended Inverter Size (kW)", f"{inverter_size:.2f}")

        if inputs["backup_hours"] > 0:
            daily_backup_load = inputs["daily_consumption"] / 24 * inputs["backup_hours"]
            battery_ah = (daily_backup_load * 1000) / (24 * 0.85)
            st.metric("Battery Capacity (Ah)", f"{battery_ah:.0f}")

        st.session_state["system_kw"] = system_kw
        st.session_state["num_panels"] = num_panels
        st.session_state["inverter_size"] = inverter_size

# ----------------------------
# TAB 3: COST ESTIMATION
# ----------------------------
with tabs[2]:
    st.subheader("💰 Cost Estimation & Report")

    if "system_kw" not in st.session_state:
        st.warning("Complete system design first.")
    else:
        kw = st.session_state["system_kw"]
        cost_modules = kw * 30000
        cost_inverter = kw * 8000
        cost_bos = kw * 10000
        total_cost = cost_modules + cost_inverter + cost_bos
        selling_price = total_cost * 1.15

        df = pd.DataFrame({
            "Component": ["PV Modules", "Inverter", "Mounting + BOS", "Total Cost", "Selling Price (w/ Margin)"],
            "Cost (₹)": [cost_modules, cost_inverter, cost_bos, total_cost, selling_price],
        })

        st.table(df)
        st.success(f"💸 **Estimated Selling Price:** ₹{selling_price:,.0f}")

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("📥 Download Cost Breakdown", csv, "solar_cost_estimate.csv", "text/csv")

# ----------------------------
# FOOTER
# ----------------------------
st.markdown("---")
st.caption("🌿 © 2025 LeleOrganics | Designed & Powered by SolarPro Cloud. All rights reserved.")
