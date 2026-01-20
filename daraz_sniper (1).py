import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import NoSuchElementException
import time
import random
import re

def get_product_details(driver, product_url):
    """
    Scrapes detailed information from a single product page with final polishes,
    including Sold Count, case-insensitive seller search, and an aggressive price finder.
    """
    driver.get(product_url)
    time.sleep(random.uniform(2, 4))

    def get_text(xpath):
        try:
            return driver.find_element(By.XPATH, xpath).text
        except NoSuchElementException:
            return "Not Found"

    def get_attribute(xpath, attribute):
        try:
            return driver.find_element(By.XPATH, xpath).get_attribute(attribute)
        except NoSuchElementException:
            return "Not Found"

    product_data = {}

    # Critical metrics
    product_data['Product Name'] = get_text('(//h1)[1]')
    product_data['Sold Count'] = get_text("(//*[contains(text(), 'Sold') and not(self::script)])[1]")
    seller_xpath = "(//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'sold by')]/following-sibling::*//a)[1]"
    product_data['Seller Name'] = get_text(seller_xpath)
    
    price = get_text("(//span[contains(text(), '৳')])[1]")
    if price == "Not Found":
        price = get_text("(//div[contains(@class, 'pdp-product-price')]//span)[1]")
    product_data['Current Price'] = price

    # Other data points
    product_data['Star Rating'] = get_text("(//*[contains(text(), '/5')])[1]")
    product_data['Total Reviews'] = get_text("(//a[contains(text(), 'Ratings') or contains(text(), 'Reviews')])[1]")
    product_data['Original Price'] = get_text("(//del[contains(text(), '৳')])[1]")
    product_data['Discount'] = get_text("(//span[contains(text(), '%')])[1]")
    product_data['Positive Seller Rating'] = get_text("//*[contains(text(), 'Positive Seller Ratings')]/following-sibling::*[1]")
    product_data['Ship on Time'] = get_text("//*[contains(text(), 'Ship on Time')]/following-sibling::*[1]")
    product_data['Return Policy'] = get_text("//*[contains(text(), 'Days Returns')]")
    product_data['Main Image URL'] = get_attribute("(//div[contains(@class, 'gallery-preview-panel')]//img)[1]", 'src')
    product_data['Product URL'] = product_url

    return product_data

def clean_data(df):
    """Cleans and structures the raw scraped data in the DataFrame."""
    
    def clean_price(price_str):
        # Handle non-string types and the "Not Found" case first
        if not isinstance(price_str, str) or price_str == "Not Found":
            return 0.0
        
        # Remove all characters that are not a digit or a decimal point
        cleaned_str = re.sub(r'[^\d.]', '', price_str)
        
        # If the resulting string is empty or just a dot, return 0.0
        if not cleaned_str or cleaned_str == '.':
            return 0.0
            
        # Otherwise, convert to float
        return float(cleaned_str)

    def clean_sold_count(sold_str):
        if not isinstance(sold_str, str): return 0
        sold_str = sold_str.lower()
        numbers = re.findall(r'[\d.]+', sold_str)
        if not numbers: return 0
        
        num = float(numbers[0])
        if 'k' in sold_str:
            return int(num * 1000)
        elif 'm' in sold_str:
            return int(num * 1000000)
        return int(num)

    def clean_rating(rating_str):
        if not isinstance(rating_str, str): return 0.0
        numbers = re.findall(r'[\d.]+', rating_str)
        return float(numbers[0]) if numbers else 0.0
    
    def clean_percentage(perc_str):
        if not isinstance(perc_str, str): return 0
        numbers = re.findall(r'\d+', perc_str)
        return int(numbers[0]) if numbers else 0

    df['Current Price'] = df['Current Price'].apply(clean_price)
    df['Original Price'] = df['Original Price'].apply(clean_price)
    df['Sold Count'] = df['Sold Count'].apply(clean_sold_count)
    df['Star Rating'] = df['Star Rating'].apply(clean_rating)
    df['Total Reviews'] = df['Total Reviews'].apply(clean_sold_count) # Same logic as sold count for 'k' etc.
    df['Discount'] = df['Discount'].apply(clean_percentage)
    df['Positive Seller Rating'] = df['Positive Seller Rating'].apply(clean_percentage)
    df['Ship on Time'] = df['Ship on Time'].apply(clean_percentage)

    return df

def main():
    keyword = input("Enter the product keyword to search on Daraz: ")
    
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    
    search_url = f"https://www.daraz.com.bd/catalog/?q={keyword.replace(' ', '+')}&sort=order"
    
    print(f"Going to search URL: {search_url}")
    driver.get(search_url)
    time.sleep(random.uniform(3, 5))

    product_elements = driver.find_elements(By.CSS_SELECTOR, '[data-qa-locator="product-item"] a[href]')
    if not product_elements:
        print("Could not find any products. The page structure might have changed.")
        driver.quit()
        return

    product_links = [elem.get_attribute('href') for elem in product_elements[:5]]
    print(f"Found {len(product_links)} product links to scrape.")
    
    all_products_data = []
    
    for i, link in enumerate(product_links):
        print(f"\n--- Scraping Product {i+1}/{len(product_links)} ---")
        print(f"URL: {link}")
        details = get_product_details(driver, link)
        all_products_data.append(details)
        print("Progress: Scraped successfully.")
        
    driver.quit()
    
    if not all_products_data:
        print("No data was scraped. Exiting.")
        return

    df = pd.DataFrame(all_products_data)
    
    # --- New Steps: Clean data and print summary table ---
    print("\nCleaning scraped data...")
    cleaned_df = clean_data(df.copy())
    
    print("\n--- Scraped Data Summary ---")
    print(cleaned_df.to_string())
    # ----------------------------------------------------

    # Reorder columns
    cols = [
        'Product Name', 'Sold Count', 'Current Price', 'Star Rating', 'Total Reviews', 
        'Seller Name', 'Original Price', 'Discount', 'Positive Seller Rating', 
        'Ship on Time', 'Warranty', 'SKU', 'Brand', 'Return Policy', 'Main Image URL', 'Product URL'
    ]
    existing_cols = [col for col in cols if col in cleaned_df.columns]
    final_df = cleaned_df[existing_cols]

    csv_filename = f"daraz_analysis_{keyword.replace(' ', '_')}.csv"
    final_df.to_csv(csv_filename, index=False)
    
    print(f"\n\nAnalysis complete. Clean data saved to '{csv_filename}'")

if __name__ == "__main__":
    main()
