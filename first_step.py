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
        time.sleep(3) 

        # --- THE FIX: AUTO-SCROLL ---
        print("--> Scrolling to trigger 'Lazy Load' images...")
        for i in range(1, 6): # Scroll down 5 times
            driver.execute_script(f"window.scrollTo(0, {i * 800});")
            time.sleep(1.5) # Wait for images to pop in
        
        # Scroll back to top just in case
        driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(1)

        print("--> Harvesting Product Cards...")
        
        # Find every container that holds a Price (৳)
        cards = driver.find_elements(By.XPATH, "//div[.//span[contains(text(), '৳')]]")
        
        harvested_data = []
        unique_links = set()

        for card in cards:
            try:
                # --- 1. PRICE ---
                try:
                    price = card.find_element(By.XPATH, ".//span[contains(text(), '৳')]").text
                except:
                    continue 

                # --- 2. IMAGE (Robust) ---
                img_link = "N/A"
                name = "N/A"
                try:
                    # Find image tag
                    img_el = card.find_element(By.TAG_NAME, "img")
                    
                    # PRIORITY 1: 'data-src' (The high-res hidden link)
                    img_link = img_el.get_attribute("data-src")
                    
                    # PRIORITY 2: 'src' (Standard link)
                    if not img_link:
                        img_link = img_el.get_attribute("src")
                    
                    # PRIORITY 3: 'data-ks-lazyload' (Another backup)
                    if not img_link or "data:image" in img_link:
                        img_link = img_el.get_attribute("data-ks-lazyload")

                    # Name from Alt
                    name = img_el.get_attribute("alt")
                except:
                    pass
                
                # Name Fallback
                if not name or name == "N/A":
                    try:
                        name = card.find_element(By.XPATH, ".//a[contains(@id, 'title')]").text
                    except:
                        pass

                if not name: continue 

                # --- 3. SOLD COUNT ---
                sold = "0 Sold"
                try:
                    sold = card.find_element(By.XPATH, ".//*[contains(text(), 'Sold')]").text
                except:
                    pass 

                # --- 4. RATINGS ---
                ratings = "0"
                try:
                    ratings = card.find_element(By.XPATH, ".//span[contains(text(), '(')]").text
                except:
                    pass

                # --- 5. PRODUCT LINK ---
                try:
                    link = card.find_element(By.TAG_NAME, "a").get_attribute("href")
                except:
                    link = "N/A"

                if link in unique_links: continue
                unique_links.add(link)

                harvested_data.append({
                    "Name": name,
                    "Price": price,
                    "Sold/Month": sold,
                    "Ratings": ratings,
                    "Product Link": link,
                    "Image Link": img_link
                })
                
                if len(harvested_data) >= 40: break

            except Exception:
                continue

        # REPORT
        if harvested_data:
            df = pd.DataFrame(harvested_data)
            print(f"\n--> Success! Captured {len(harvested_data)} items.")
            print(df[["Name", "Sold/Month", "Image Link"]].head(15).to_string())
            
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
