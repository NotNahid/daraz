import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
import time

def main():
    keyword = input("Enter keyword (e.g., Smart TV): ")
    
    # 1. SETUP
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    
    url = f"https://www.daraz.com.bd/catalog/?q={keyword.replace(' ', '+')}&sort=order"
    print(f"--> Scanning Page 1: {url}")
    
    try:
        driver.get(url)
        time.sleep(5) 

        print("--> Harvesting Product Cards...")
        
        # Strategy: Find the Card Container directly using the Price '৳' as an anchor
        # This finds every "box" that has a price inside it.
        cards = driver.find_elements(By.XPATH, "//div[.//span[contains(text(), '৳')]]")
        
        harvested_data = []
        unique_check = set()

        for card in cards:
            try:
                # 1. GET PRICE (If no price, it's not a product card)
                try:
                    price = card.find_element(By.XPATH, ".//span[contains(text(), '৳')]").text
                except:
                    continue # Skip garbage divs
                
                # 2. GET NAME (The Fix)
                # Try getting the Image 'alt' text (It's always the clean product name)
                name = "N/A"
                try:
                    img = card.find_element(By.TAG_NAME, "img")
                    name = img.get_attribute("alt")
                except:
                    # Backup: Try the Title Link ID
                    try:
                        name = card.find_element(By.XPATH, ".//a[contains(@id, 'title')]").text
                    except:
                        pass

                if not name: continue # Skip if no name found

                # 3. GET SOLD COUNT
                sold = "0 Sold"
                try:
                    sold = card.find_element(By.XPATH, ".//*[contains(text(), 'Sold')]").text
                except:
                    pass 

                # 4. GET LINK
                try:
                    link = card.find_element(By.TAG_NAME, "a").get_attribute("href")
                except:
                    link = "N/A"

                # Deduplication
                if link in unique_check: continue
                unique_check.add(link)

                harvested_data.append({
                    "Name": name,
                    "Price": price,
                    "Velocity": sold,
                    "Link": link
                })
                
                if len(harvested_data) >= 40: break

            except Exception:
                continue

        # REPORT
        if harvested_data:
            df = pd.DataFrame(harvested_data)
            print(f"\n--> Success! Captured {len(harvested_data)} items.")
            # Show the first 5 rows to verify Name is fixed
            print(df[["Name", "Price", "Velocity"]].head(5).to_string())
            
            filename = f"daraz_harvest_{keyword.replace(' ', '_')}.csv"
            df.to_csv(filename, index=False)
            print(f"\nSaved to {filename}")
        else:
            print("No items found.")

    except Exception as e:
        print(f"Error: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    main()
