# 🏠 Stability-Adjusted Rental Yield (SARY) Metric

**Author:** Arnold Tan  
**Date:** November 2025  
**Project Type:** Data Analytics / Real Estate Insight  
**Languages:** Python (Pandas, Matplotlib, Seaborn, Jupyter)

---

## 📘 Overview

This project develops an **innovative metric for Australian residential property investors** called the **Stability-Adjusted Rental Yield (SARY)**.  
SARY identifies suburbs with **consistent and reliable rental performance**, helping investors prioritise stability over short-term volatility.

Originally designed to combine **rental yield**, **volatility**, **vacancy rates**, and **price growth**, the metric was adapted into a **rent-only version** when price data was unavailable—preserving analytical integrity while maintaining comparability across regions.

---

## ⚙️ Core Metric

### 1️⃣ Definition

The **Stability-Adjusted Rental Yield (SARY)** measures rent reliability:

\[
SARY_w = \frac{avg\_yield}{yield\_sd} \times (1 - clipped\_vacancy)
\]

- `avg_yield`: average rental yield (annualised)
- `yield_sd`: volatility (standard deviation) of yield
- `clipped_vacancy`: vacancy rate limited to a set cap (e.g., 12%)

Values are then scaled between 0 and 1:

\[
SARY_w^* = robust\_scale(SARY_w)
\]

Finally, if price growth data exists:

\[
SARYC = w_s \times SARY_w^* + w_g \times CAGR^*
\]

where:
- `w_s` = weight for rental stability  
- `w_g` = weight for capital growth  

---

## 🧮 How It Works

1. **Data Ingestion**
   - Downloads and parses public rental datasets (NSW, VIC).
   - Cleans column headers and standardises formats.
   - Harmonises multiple state files into one combined dataset.

2. **Computation**
   - Aggregates suburb-level metrics over time.
   - Calculates yield or rent volatility and stability score.
   - Applies percentile-based scaling (5th–95th).

3. **Visualisation**
   - Horizontal bar chart of **Top 10 stable suburbs**.
   - **Scatter plot** of average rent vs volatility.
   - **Distribution** and **statewise boxplots** to show the stability landscape.

4. **Export**
   - Outputs a cleaned, ranked CSV (`data/processed/sary_scores.csv`).
   - Saves charts to `reports/figures/`.

---

## 📊 Example Outputs

- **Top 10 Stability Chart:** highlights suburbs like *Ku-Ring-Gai*, *Willoughby*, and *Lane Cove* as highly stable.
- **Scatter Plot:** shows that higher-rent suburbs tend to exhibit lower volatility.
- **Distribution Chart:** reveals the overall spread and clustering of SARY scores.

---

## 💡 Interpretation

- **Higher SARYC →** More consistent, stable rental markets.  
- **Lower SARYC →** Volatile or incomplete rental histories.  
- The rent-only version focuses on stability of rental returns, not total return potential.

---

## 🔍 Assumptions

- State-provided rent data is accurate and representative.
- Rent volatility (CV) is a reasonable proxy for yield risk.
- Missing vacancy or price data does not systematically bias results.
- Suburbs are treated independently for comparability.

---

## ⚠️ Limitations & Future Improvements

- Missing vacancy and price data limit full yield-based analysis.
- Header detection for some state datasets is brittle.
- Sparse suburb histories produce unstable volatility estimates.

**With more time**, the project could:
- Integrate national price and vacancy datasets.
- Apply forecasting for rent stability trends.
- Expand to an interactive dashboard for investors.

---

## 🧭 Project Structure

