import streamlit as st
import pandas as pd
import numpy as np
import io
import math

st.set_page_config(page_title="Material Weight Estimator", layout="wide")
st.title("📦 Material Weight Estimator (for Fabrication BOM)")
st.markdown("Upload your BOM `.csv` file to calculate estimated weights based on material dimensions and type.")

# --- Constants ---
DENSITY_STEEL = 7850  # kg/m³
ISMC_150_WPM = 16.4   # kg/m
ISMC_75_WPM = 7.1     # kg/m
PIPE_WPM = {15: 1.29, 25: 2.39, 32: 3.22, 50: 5.43, 80: 10.3, 100: 14.7, 150: 22.8, 200: 28.9}  # kg/m (approx SCH40)

# --- File Upload ---
uploaded_file = st.file_uploader("📤 Upload CSV file", type=["csv"])

if uploaded_file:
    df = pd.read_csv(uploaded_file)
    st.success("✅ File uploaded successfully!")

    # --- Ensure column names are standardized ---
    df.columns = [c.strip().lower() for c in df.columns]
    cols = df.columns.tolist()

    # Expected columns: sr.no, item category, qty, uom, part name, dim, size1, size2
    # Auto-detect likely columns
    qty_col = next((c for c in cols if "qty" in c), None)
    name_col = next((c for c in cols if "part" in c or "item" in c), None)
    size1_col = next((c for c in cols if "size1" in c or "length" in c), None)
    size2_col = next((c for c in cols if "size2" in c or "width" in c), None)
    dim_col = next((c for c in cols if "dim" in c or "thick" in c), None)
    uom_col = next((c for c in cols if "uom" in c), None)

    # Create new weight columns
    df["Weight_per_Item_kg"] = 0.0
    df["Total_Weight_kg"] = 0.0

    for i, row in df.iterrows():
        try:
            qty = float(row.get(qty_col, 1))
            name = str(row.get(name_col, "")).upper()
            t = float(str(row.get(dim_col, "0")).replace("mm", "").strip()) / 1000  # m
            s1 = float(str(row.get(size1_col, "0")).replace("mm", "").strip()) / 1000  # m
            s2 = float(str(row.get(size2_col, "0")).replace("mm", "").strip()) / 1000  # m

            weight = 0.0

            # --- PLATE ---
            if "PLATE" in name:
                if t > 0 and s1 > 0 and s2 > 0:
                    vol = t * s1 * s2
                    weight = vol * DENSITY_STEEL

            # --- PIPE ---
            elif "PIPE" in name:
                nb = None
                for nb_cand in PIPE_WPM.keys():
                    if str(nb_cand) in name:
                        nb = nb_cand
                        break
                length = s1 if s1 > 0 else 1
                if nb and row.get(uom_col, "").upper().startswith("M"):
                    weight = PIPE_WPM[nb] * length
                elif nb:
                    weight = PIPE_WPM[nb]

            # --- CHANNEL ---
            elif "CHANNEL" in name and "150" in name:
                length = s2 if s2 > 0 else (s1 if s1 > 0 else 1)
                weight = ISMC_150_WPM * length
            elif "CHANNEL" in name and "75" in name:
                length = s2 if s2 > 0 else (s1 if s1 > 0 else 1)
                weight = ISMC_75_WPM * length

            # --- ANGLE ---
            elif "ANGLE" in name:
                weight = 4.5 * (s2 if s2 > 0 else 1)  # simple estimate

            # --- BOLT / NUT / WASHER ---
            elif "BOLT" in name or "NUT" in name or "WASHER" in name:
                if "M24" in name:
                    weight = 1.2
                elif "M20" in name:
                    weight = 0.6
                elif "M16" in name:
                    weight = 0.25
                elif "M12" in name:
                    weight = 0.1
                elif "M10" in name:
                    weight = 0.07
                else:
                    weight = 0.05

            df.loc[i, "Weight_per_Item_kg"] = round(weight, 3)
            df.loc[i, "Total_Weight_kg"] = round(weight * qty, 3)
        except Exception as e:
            df.loc[i, "Weight_per_Item_kg"] = 0
            df.loc[i, "Total_Weight_kg"] = 0

    total_weight = df["Total_Weight_kg"].sum()
    st.metric(label="Estimated Total Weight (kg)", value=f"{total_weight:,.2f}")

    st.dataframe(df.head(30))

    # --- Downloadable CSV ---
    output = io.BytesIO()
    df.to_csv(output, index=False)
    output.seek(0)
    st.download_button(
        label="📥 Download CSV with Weights",
        data=output,
        file_name="BOM_with_weights.csv",
        mime="text/csv",
    )

    st.caption("Weight estimations are approximate — based on carbon steel (7850 kg/m³) and standard SCH40 pipe data.")
else:
    st.info("👆 Upload your BOM CSV file above to begin.")
