import streamlit as st
import pandas as pd
import plotly.express as px
import os
import time
import glob
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

# --- PAGE CONFIG ---
st.set_page_config(page_title="Daraz Intel One", page_icon="🚀", layout="wide")

# Custom CSS
st.markdown("""
<style>
    [data-testid="stMetricValue"] { font-size: 24px; color: #00FF99; }
    div.stButton > button { background-color: #FF4B4B; color: white; border-radius: 8px; width: 100%; }
</style>
""", unsafe_allow_html=True)

# --- GLOBAL SETTINGS ---
# Define these outside to ensure they exist for the loader
sourcing_cost_default = 500
shipping_cost_default = 60

# --- ENGINE: THE SCRAPER FUNCTION ---
def run_scraper(keyword):
    """Runs the Headless Chrome Scraper and returns a DataFrame"""
    try:
        options = Options()
        options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36")
        
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        
        url = f"https://www.daraz.com.bd/catalog/?q={keyword.replace(' ', '+')}&sort=order"
        driver.get(url)
        
        # Progress Bar Logic
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        status_text.text("⚡ scrolling page...")
        for i in range(1, 6):
            driver.execute_script(f"window.scrollTo(0, {i * 800});")
            time.sleep(1)
            progress_bar.progress(i * 10)
            
        driver.execute_script("window.scrollTo(0, 0);")
        status_text.text("⚡ harvesting data...")
        
        cards = driver.find_elements(By.XPATH, "//div[.//span[contains(text(), '৳')]]")
        
        data = []
        unique_links = set()
        
        for idx, card in enumerate(cards):
            try:
                # Price
                try: price = card.find_element(By.XPATH, ".//span[contains(text(), '৳')]").text
                except: continue
                
                # Image & Name
                img_link = "N/A"
                name = "N/A"
                try:
                    img_el = card.find_element(By.TAG_NAME, "img")
                    img_link = img_el.get_attribute("data-src") or img_el.get_attribute("src")
                    if img_link and "data:image" in img_link:
                        img_link = img_el.get_attribute("data-ks-lazyload")
                    name = img_el.get_attribute("alt")
                except: pass
                
                # Name Fallback
                if not name or name == "N/A":
                    try: name = card.find_element(By.XPATH, ".//a[contains(@id, 'title')]").text
                    except: pass
                
                if not name: continue

                # Sold Count
                sold = "0"
                try: sold = card.find_element(By.XPATH, ".//*[contains(text(), 'Sold')]").text
                except: pass 
                
                # Reviews
                reviews = "0"
                try: reviews = card.find_element(By.XPATH, ".//span[contains(text(), '(')]").text
                except: pass

                # Link
                try: link = card.find_element(By.TAG_NAME, "a").get_attribute("href")
                except: link = "N/A"

                if link in unique_links: continue
                unique_links.add(link)
                
                data.append({
                    "Name": name,
                    "Price": price,
                    "Sold/Month": sold,
                    "Ratings": reviews,
                    "Product Link": link,
                    "Image Link": img_link
                })
                
                if len(data) >= 40: break
                
            except: continue
            
        driver.quit()
        progress_bar.progress(100)
        status_text.text("✅ Scan Complete!")
        time.sleep(1)
        status_text.empty()
        progress_bar.empty()
        
        return pd.DataFrame(data)

    except Exception as e:
        st.error(f"Scraper Error: {e}")
        return pd.DataFrame()

# --- APP LOGIC ---

# Sidebar for Input
with st.sidebar:
    st.title("🕷️ Daraz Scanner")
    target_keyword = st.text_input("Enter Product Keyword", "Smart Watch")
    
    if st.button("🚀 START SCANNING"):
        with st.spinner("Initializing Digital Eyes..."):
            new_df = run_scraper(target_keyword)
            if not new_df.empty:
                # Save to CSV
                filename = f"daraz_{target_keyword.replace(' ', '_')}.csv"
                new_df.to_csv(filename, index=False)
                st.success(f"Found {len(new_df)} items!")
                time.sleep(1)
                st.rerun() # Refresh app to show new data
            else:
                st.error("No items found. Try a different keyword.")

    st.divider()
    
    # Profit Simulator
    st.subheader("💰 Profit Calc")
    sourcing_cost = st.number_input("Sourcing Cost (৳)", value=sourcing_cost_default, step=50)
    shipping_cost = st.number_input("Ad/Ship Cost (৳)", value=shipping_cost_default, step=10)

# --- LOAD DATA AUTOMATICALLY ---
def load_latest_data():
    try:
        list_of_files = glob.glob('daraz_*.csv') 
        if not list_of_files: return pd.DataFrame(), None
        latest_file = max(list_of_files, key=lambda x: os.path.getctime(x))
        df = pd.read_csv(latest_file)
        
        # --- ROBUST CLEANING (Safety Net) ---
        
        # 1. Price
        if 'Price' in df.columns:
            df['Price_Clean'] = df['Price'].astype(str).str.replace('৳', '').str.replace(',', '').str.strip()
            df['Price_Clean'] = pd.to_numeric(df['Price_Clean'], errors='coerce').fillna(0)
        else:
            df['Price_Clean'] = 0
        
        # 2. Sold Count (THE FIX: Check multiple names and default to 0)
        col_sold = None
        if 'Sold/Month' in df.columns: col_sold = 'Sold/Month'
        elif 'Velocity' in df.columns: col_sold = 'Velocity'
        
        if col_sold:
            df['Sold_Clean'] = df[col_sold].astype(str).str.lower().str.replace('sold/month', '').str.replace('sold', '').str.replace(',', '').str.strip()
            df['Sold_Clean'] = pd.to_numeric(df['Sold_Clean'], errors='coerce').fillna(0)
        else:
            df['Sold_Clean'] = 0 # Prevent KeyError
            
        # 3. Reviews
        if 'Ratings' in df.columns:
            df['Reviews_Clean'] = df['Ratings'].astype(str).str.replace('(', '').str.replace(')', '').str.replace(',', '').str.strip()
            df['Reviews_Clean'] = pd.to_numeric(df['Reviews_Clean'], errors='coerce').fillna(0)
        else:
            df['Reviews_Clean'] = 0

        # 4. Math
        df['Est_Revenue'] = df['Price_Clean'] * df['Sold_Clean']
        df['Est_Profit'] = df['Price_Clean'] - (sourcing_cost + shipping_cost)
        df['Margin_%'] = (df['Est_Profit'] / df['Price_Clean']) * 100
        
        return df, latest_file
    except Exception as e:
        st.error(f"Data Load Error: {e}")
        return pd.DataFrame(), None

df, filename = load_latest_data()

# --- MAIN DASHBOARD ---
st.title("🚀 Daraz Intelligence Pro")

if df.empty:
    st.info("👋 Welcome! Enter a keyword in the sidebar and click **START SCANNING** to begin.")
    st.stop()

st.caption(f"Analyzing Data: `{filename}`")

# KPI ROW
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Sales", f"{int(df['Sold_Clean'].sum()):,} Units")
k2.metric("Market Revenue", f"৳ {int(df['Est_Revenue'].sum()):,}")
k3.metric("Avg Price", f"৳ {int(df['Price_Clean'].mean())}")
k4.metric("Avg Profit", f"৳ {int(df['Est_Profit'].mean())}")

# TABS
t1, t2 = st.tabs(["💎 Product Finder", "📉 Strategy Map"])

with t1:
    # Filter by Sales
    max_sales = int(df['Sold_Clean'].max()) if not df.empty else 100
    min_sales_filter = st.slider("Filter by Min Sales", 0, max_sales, 0)
    filtered_df = df[df['Sold_Clean'] >= min_sales_filter]
    
    # Table
    max_rev = float(df['Est_Revenue'].max()) if not df.empty else 1000.0
    st.dataframe(
        filtered_df.sort_values(by="Est_Profit", ascending=False),
        column_config={
            "Image Link": st.column_config.ImageColumn("Preview", width="small"),
            "Product Link": st.column_config.LinkColumn("Product Name", display_text=r"https://www.daraz.com.bd/products/(.*?)-i\d+.*"),
            "Price_Clean": st.column_config.NumberColumn("Price", format="৳%d"),
            "Est_Revenue": st.column_config.ProgressColumn("Revenue", format="৳%f", min_value=0, max_value=max_rev),
            "Margin_%": st.column_config.NumberColumn("Margin", format="%d%%"),
        },
        use_container_width=True,
        hide_index=True,
        height=600
    )

with t2:
    st.subheader("Competition vs Demand")
    fig = px.scatter(
        df, x="Reviews_Clean", y="Sold_Clean", 
        size="Est_Revenue", color="Margin_%", 
        hover_name="Name", template="plotly_dark",
        labels={"Reviews_Clean": "Competition (Reviews)", "Sold_Clean": "Demand (Sales)"},
        title="Find the Top-Left Dots (High Sales, Low Reviews)"
    )
    st.plotly_chart(fig, use_container_width=True)
