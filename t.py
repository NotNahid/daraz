import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import NoSuchElementException
import time
import random

def get_product_details(driver, product_url):
    """Scrapes deep data using 'Smart Finders' (XPaths)."""
    driver.get(product_url)
    time.sleep(random.uniform(2, 4))

    def get_text(xpath):
        try:
            return driver.find_element(By.XPATH, xpath).text.strip()
        except:
            return "Not Found"

    def get_attribute(xpath, attr):
        try:
            return driver.find_element(By.XPATH, xpath).get_attribute(attr)
        except:
            return "Not Found"

    data = {}
    
    # 1. BASICS
    data['Product Name'] = get_text("(//h1)[1]")
    data['Current Price'] = get_text("(//span[contains(text(), '৳')])[1]")
    if data['Current Price'] == "Not Found":
         data['Current Price'] = get_text("//div[@class='pdp-price pdp-price_type_normal']") # Backup
    
    # 2. INTELLIGENCE (The stuff you really want)
    # Finds "1.2k Sold" by looking for the word "Sold" anywhere
    data['Sold Count'] = get_text("//*[contains(text(), 'Sold')]") 
    
    # Finds "Sold by X" case-insensitive
    data['Seller Name'] = get_text("(//*[contains(translate(text(), 'S', 's'), 'sold by')]/following-sibling::*//a)[1]")
    
    # Ratings
    data['Rating'] = get_text("(//*[contains(text(), '/5')])[1]")
    data['Reviews'] = get_text("(//*[contains(text(), 'Ratings')])[1]")

    # 3. DEEP DETAILS
    data['Warranty'] = get_text("//li[contains(translate(., 'W', 'w'), 'warranty')]")
    data['Return Policy'] = get_text("//div[contains(text(), 'Returns')]")
    data['Ship On Time'] = get_text("//div[contains(text(), 'Ship on Time')]/following-sibling::div")
    data['Seller Rating'] = get_text("//div[contains(text(), 'Positive Seller')]/following-sibling::div")
    
    data['URL'] = product_url
    return data

def main():
    keyword = input("Enter keyword (e.g., Smart TV): ")
    
    # Cloud Shell Options
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    
    # The "Sort by Orders" Trick
    url = f"https://www.daraz.com.bd/catalog/?q={keyword.replace(' ', '+')}&sort=order"
    print(f"--> Scanning: {url}")
    
    try:
        driver.get(url)
        time.sleep(5) # Give it time to load

        # --- THE FIX: BROAD NET STRATEGY ---
        # Instead of looking for "gridItem", we grab ALL links (a tags)
        # and keep only the ones that go to a product page.
        all_links = driver.find_elements(By.TAG_NAME, "a")
        
        product_links = []
        for link in all_links:
            try:
                href = link.get_attribute("href")
                # Filter: Must contain '/products/' and not be a review link
                if href and "/products/" in href and "review" not in href:
                    if href not in product_links:
                        product_links.append(href)
            except:
                continue

        # Keep top 5 unique links
        final_links = product_links[:5]
        
        print(f"--> Found {len(final_links)} Best Sellers. Starting Deep Dive...")
        
        results = []
        for i, link in enumerate(final_links):
            print(f"Scraping {i+1}/{len(final_links)}...")
            info = get_product_details(driver, link)
            results.append(info)
            
        # Save
        if results:
            df = pd.DataFrame(results)
            csv_name = f"daraz_analysis_{keyword.replace(' ', '_')}.csv"
            df.to_csv(csv_name, index=False)
            print(f"\nSUCCESS! Saved to {csv_name}")
            print(df[['Product Name', 'Current Price', 'Sold Count']].to_string())
        else:
            print("No data extracted.")

    except Exception as e:
        print(f"Error: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    main()
