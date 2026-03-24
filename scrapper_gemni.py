import requests
import pandas as pd
from bs4 import BeautifulSoup
import time
from io import StringIO 
import os 
##test commit
# --- CONFIGURATION ---
# 🛠️ UPDATED BASE_URL: Now includes vl=50 (Value Min) and cnt=200 (Count)
BASE_URL = "http://openinsider.com/screener?s=&o=&pl=&ph=&ll=&lh=&fd=730&fdr=&td=0&tdr=&fdlyl=&fdlyh=&daysago=&xp=1&vl=20&vh=&ocl=&och=&sic1=-1&sicl=100&sich=9999&isofficer=1&iscob=1&isceo=1&ispres=1&iscoo=1&iscfo=1&isgc=1&isvp=1&isdirector=1&istenpercent=1&isother=1&grp=0&nfl=&nfh=&nil=&nih=&nol=&noh=&v2l=&v2h=&oc2l=&oc2h=&sortcol=0&cnt=1000&page=1"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36'
}

# Define the final list of columns for the dataset (16 columns)
FINAL_CLEAN_HEADERS = [
    'Filing Date', 'Trade Date', 'Ticker', 'Company Name', 'Insider Name',
    'Title', 'Trade Type', 'Price', 'Qty', 'Owned', 'ΔOwn', 
    'Value', '1d', '1w', '1m', '6m' 
]
# --------------------------------------------------------

def scrape_openinsider_trades(max_pages: int = 1) -> pd.DataFrame:
    all_trades = [] 
    current_page = 1
    
    print("-" * 50)
    print(f"Starting OpenInsider extraction for {max_pages} page(s) (1000 trades/page)...")
    
    while current_page <= max_pages:
        # Appends the page number to the end of the new URL
        target_url = BASE_URL.rsplit('page=', 1)[0].rstrip('&') + f"&page={current_page}"
        print(f"-> Fetching Page {current_page} of {max_pages}")
        
        try:
            response = requests.get(target_url, headers=HEADERS)
            response.raise_for_status()
            time.sleep(1.5) 
        except requests.exceptions.RequestException as e:
            print(f"Error fetching page {current_page} (HTTP Issue): {e}. Stopping.")
            break 
            
        soup = BeautifulSoup(response.text, 'html.parser')
        table = soup.find('table', {'id': 'table_result'}) or soup.find('table', {'class': 'tinytable'})

        if table is None:
            print(f"No data table found on Page {current_page}. Assuming end of results.")
            break
        
        # --- MANUAL DATA EXTRACTION LOGIC (The Date Fix) ---
        rows = table.find_all('tr')
        data_rows = rows[2:] 

        manual_data = []
        for row in data_rows:
            cols = row.find_all('td')
            if len(cols) < 15: 
                continue 
            
            # 1. Filing Date (Index 1 - Extracted from the link)
            filing_cell = cols[1] 
            filing_link_tag = filing_cell.find('a')
            filing_date = filing_link_tag.text.strip() if filing_link_tag else ""
            
            # 2. Trade Date (Index 2)
            trade_date = cols[2].text.strip()

            # 3. Ticker (Index 3)
            ticker = cols[3].text.strip()
            
            # The rest of the data (Index 4 onwards)
            other_data = [col.text.strip() for i, col in enumerate(cols) if i >= 4]
            
            manual_row = [filing_date, trade_date, ticker] + other_data
            manual_data.append(manual_row)

        
        if not manual_data:
            print(f"Page {current_page} returned no data rows. Final page reached.")
            break

        page_df = pd.DataFrame(manual_data)
        
        # --- Final Data Cleaning and Assignment ---
        
        final_headers_to_use = FINAL_CLEAN_HEADERS[:page_df.shape[1]]
        
        if page_df.shape[1] == len(FINAL_CLEAN_HEADERS): 
            page_df.columns = FINAL_CLEAN_HEADERS
            
            page_df = page_df[~page_df['Trade Date'].astype(str).str.contains('Trade Date', na=False)] 
            page_df = page_df.dropna(how='all').reset_index(drop=True)

            all_trades.append(page_df)
            print(f"   ✅ Scraped {page_df.shape[0]} data rows.")
        
        else:
            print(f"\n🛑 Column Count Error on Page {current_page}. Expected {len(FINAL_CLEAN_HEADERS)}, found {page_df.shape[1]}. Stopping.")
            return pd.DataFrame() 
            
        current_page += 1

    # --- Final Consolidation ---
    if all_trades:
        final_df = pd.concat(all_trades, ignore_index=True)
        return final_df
    else:
        return pd.DataFrame()


# ==============================================================================
# 🚀 TEST EXECUTION 🚀
# ==============================================================================

# 1. SET PAGES: Set to 1 page for a quick test, or 50+ to get a large sample.
PAGES_TO_TEST = 10 

# 2. CALL THE FUNCTION
data = scrape_openinsider_trades(PAGES_TO_TEST)

# 3. OUTPUT
if not data.empty:
    output_filename = 'openinsider_final_output_200_trades.csv'
    data.to_csv(output_filename, index=False)
    
    print("\n" + "=" * 50)
    print("🎉 SUCCESS! Final Data Preview:")
    print("==================================================")
    print(f"Total Trades Gathered (at 1000 per page): {data.shape[0]}")
    print("\nFirst 5 Rows (Checking Dates and Tickers):")
    print(data[['Filing Date', 'Trade Date', 'Ticker', 'Value']].head())
    print(f"\nData saved to {os.path.abspath(output_filename)}")
else:
    print("\nExecution finished with errors or no data found.")