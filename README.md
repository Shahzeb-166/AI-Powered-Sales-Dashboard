# 📈 Sales Intelligence Dashboard

A dark-themed, AI-powered sales analytics dashboard built with **Gradio**, **Plotly**, and **Claude (Anthropic API)**.

---

## ✨ Features

| Feature | Details |
|---|---|
| **10 preset charts** | Trends, product analysis, geo maps, customer rankings, heatmaps, sunburst |
| **AI Chart Builder** | Type any question in plain English → Claude writes + runs the Plotly code live |
| **Multi-turn AI memory** | Follow-up prompts remember previous questions in the session |
| **Sidebar filters** | Filter by Year, Product Line, Country, Order Status — all charts update together |
| **CSV upload** | Drop in your own dataset (same column schema) — dashboard adapts instantly |
| **Large dataset ready** | Optimised dtypes + chunked loading for 10–30 lakh rows |

---

## 🗂️ Project Structure

```
sales_dashboard/
├── app.py            # Main Gradio application — run this
├── charts.py         # 10 preset Plotly chart generators
├── ai_agent.py       # Claude-powered on-demand chart engine
├── data_utils.py     # Data loading, filtering, KPI helpers
├── sample_data.csv   # Sample dataset (~80 rows)
├── requirements.txt  # Python dependencies
├── .env.example      # Environment variable template
└── README.md         # This file
```

---

## 🚀 Quick Start

### 1. Clone / download the project

```bash
cd sales_dashboard
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set your Anthropic API key

```bash
cp .env.example .env
# Open .env and paste your key:
# ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxx
```

Get a free API key at → https://console.anthropic.com

### 5. Run the dashboard

```bash
python app.py
```

Open your browser at **http://localhost:7860**

---

## 🤖 AI Chart Builder — How It Works

1. Go to the **🤖 AI Chart Builder** tab
2. Type a plain-English request, e.g.:
   - *"Show top 10 countries by revenue as a horizontal bar chart"*
   - *"Sales trend for Motorcycles and Classic Cars side by side"*
   - *"Scatter plot of MSRP vs average sales per product line"*
   - *"Which quarter had the highest cancelled orders?"*
3. Hit **⚡ Generate Chart** or press Enter
4. Claude writes Plotly code, it runs live, the chart appears
5. Follow-up questions remember context — *"Now break it down by year"*

> **Why Claude instead of Ollama?**  
> Ollama requires running a local server, downloading multi-GB model files, and is typically slower for code generation. Claude via the Anthropic API is faster, more reliable for Python/Plotly code, and needs only an API key.

---

## 📊 Using Your Own Data

Your CSV must have **the same column names** (case-sensitive) as `sample_data.csv`.  
Required columns for full functionality:

```
ORDERNUMBER, QUANTITYORDERED, PRICEEACH, ORDERLINENUMBER, SALES,
ORDERDATE, STATUS, QTR_ID, MONTH_ID, YEAR_ID, PRODUCTLINE, MSRP,
PRODUCTCODE, CUSTOMERNAME, PHONE, ADDRESSLINE1, ADDRESSLINE2, CITY,
STATE, POSTALCODE, COUNTRY, TERRITORY, CONTACTLASTNAME, CONTACTFIRSTNAME,
DEALSIZE
```

Upload via the **📁 Data Source** panel in the sidebar.

---

## ⚡ Performance Tips for Large Datasets (10–30 Lakh Rows)

The loader in `data_utils.py` already applies:
- **Downcast dtypes** (int32/int16/int8 where possible)  
- **parse_dates** at load time  
- Low-memory CSV reader  

For very large files (20L+ rows):

1. **Pre-aggregate** before loading: if you only need monthly summaries, aggregate with SQL/pandas first and load the summary.
2. **Parquet format**: convert your CSV to Parquet once — it loads ~5× faster.
   ```python
   df = pd.read_csv("big_data.csv")
   df.to_parquet("big_data.parquet")
   # then edit data_utils.py: pd.read_parquet("big_data.parquet")
   ```
3. **Scatter plot sampling**: `quantity_vs_price` already samples 3,000 rows. Adjust `sample_size` for other scatter charts.

---

## 🛠️ Customisation

### Add a new preset chart

1. Write a function in `charts.py` that accepts `df: pd.DataFrame` → returns `go.Figure`
2. Import it in `app.py`
3. Add a `gr.Plot(value=your_function(_get_df()))` in the relevant tab
4. Add it to `refresh_dashboard()` return tuple and `chart_outputs` list

### Change AI model

In `ai_agent.py`, change:
```python
model="claude-sonnet-4-20250514"
```
to any available Claude model.

---

## 📦 Dependencies

| Package | Version | Purpose |
|---|---|---|
| gradio | ≥4.44 | Web UI framework |
| plotly | ≥5.18 | Interactive charts |
| pandas | ≥2.0 | Data manipulation |
| anthropic | ≥0.40 | Claude API client |
| python-dotenv | ≥1.0 | .env loading |
| numpy | ≥1.24 | Numerical ops |

---

## 🔐 Security Note

- Your API key lives in `.env` — never commit this file to git  
- Add `.env` to your `.gitignore`  
- The AI code execution uses `exec()` in a restricted namespace — only pandas, numpy, and plotly are exposed  

---

## License

MIT — use freely, modify openly.
