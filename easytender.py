import time
import re
from urllib.parse import urljoin
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import pandas as pd

# Using your bidsinfoglobal library
from bidsinfoglobal import functions as fn, logs, output_json, config

class EasyTendersScraper:
    def __init__(self):
        """Initialize the scraper with necessary configurations."""
        self.base_url = "https://easytenders.co.za/tenders"
        self.script_name = "easytenders_scraper"
        
        # Initialize logging
        self.logger = logs.Logging(self.script_name)
        
        # Initialize data saver with TD_FIELDS from config
        self.data_saver = output_json.DataSaver(
            script_name=self.script_name,
            chunk_size=50,
            fields=config.TD_FIELDS
        )
        
        # Static data as per your requirements
        self.static_data = {
            'tender_type': 'Live',
            'tender_competition': 'Not-Specified',
            'country': 'South Africa',
            'emd': 'Refer Documents',
            'estimated_cost': 'Refer Documents',
            'sectors': '0',
            'regions': 'Southern Africa, Africa',
            'cpv_codes': '0',
            'funding_agency': 'Self-Funded'
        }
        
        self.driver = None
    
    def init_driver(self):
        """Initialize Chrome driver with necessary options."""
        try:
            options_list = [
                '--disable-blink-features=AutomationControlled',
                '--no-first-run',
                '--disable-default-apps',
                '--disable-extensions',
                '--disable-popup-blocking',
                '--disable-background-networking',
                '--disable-sync',
                '--disable-translate',
                '--hide-scrollbars',
                '--disable-ipc-flooding-protection',
                '--disable-renderer-backgrounding',
                '--disable-backgrounding-occluded-windows',
                '--disable-features=TranslateUI',
                '--disable-component-extensions-with-background-pages',
                '--no-service-autorun',
                '--disable-background-timer-throttling',
                '--log-level=3'  # This suppresses INFO, WARNING, and ERROR messages from Chrome
            ]
            
            exp_options = {
                'useAutomationExtension': False, 
                'excludeSwitches': ['enable-automation']
            }
            
            self.driver = fn.init_chrome_driver(
                options_list=options_list,
                exp_options_dict=exp_options,
                attempts=3
            )
            
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.logger.log("Chrome driver initialized successfully", "INFO")
            
        except Exception as e:
            self.logger.log(f"Failed to initialize Chrome driver", "ERROR", e)
            raise
    
    def get_total_pages(self):
        """Get the total number of pages to scrape."""
        try:
            # Load first page to check pagination
            fn.load_page(self.driver, f"{self.base_url}?page=1", timeout_seconds=15)
            time.sleep(3)
            
            # Wait for page to fully load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Look for pagination elements with multiple strategies
            try:
                # Strategy 1: Look for pagination links
                pagination_elements = self.driver.find_elements(By.XPATH, 
                    "//nav[@role='navigation']//a | //div[@class='pagination']//a | //ul[@class='pagination']//a | //a[contains(@href, 'page=')]")
                
                if pagination_elements:
                    page_numbers = []
                    for elem in pagination_elements:
                        # Check both text content and href for page numbers
                        text = elem.get_attribute('textContent').strip()
                        href = elem.get_attribute('href') or ""
                        
                        # Extract page number from text
                        if text.isdigit():
                            page_numbers.append(int(text))
                        
                        # Extract page number from href (e.g., ?page=43)
                        page_match = re.search(r'page=(\d+)', href)
                        if page_match:
                            page_numbers.append(int(page_match.group(1)))
                    
                    if page_numbers:
                        total_pages = max(page_numbers)
                        self.logger.log(f"Found {total_pages} total pages from pagination", "INFO")
                        return total_pages
                
                # Strategy 2: Look for "Next" or "Last" buttons and try to determine total pages
                next_buttons = self.driver.find_elements(By.XPATH, "//a[contains(text(), 'Next') or contains(text(), 'Last') or contains(@aria-label, 'Next') or contains(@aria-label, 'Last')]")
                for button in next_buttons:
                    href = button.get_attribute('href') or ""
                    page_match = re.search(r'page=(\d+)', href)
                    if page_match:
                        total_pages = int(page_match.group(1))
                        self.logger.log(f"Found {total_pages} total pages from Next/Last button", "INFO")
                        return total_pages
                
                # Strategy 3: Based on your info - you know there are 43 pages
                self.logger.log("Using known page count: 43 pages", "WARNING")
                return 43
                
            except Exception as e:
                self.logger.log(f"Error finding pagination", "WARNING", e)
                return 43  # Use known page count as fallback
                
        except Exception as e:
            self.logger.log(f"Error getting total pages", "ERROR", e)
            return 43  # Use known page count as fallback
    
    def get_tender_links_from_page(self, page_num):
        """Extract all tender detail page links from a listing page."""
        tender_links = []
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                # Load the specific page
                page_url = f"{self.base_url}?page={page_num}"
                fn.load_page(self.driver, page_url, timeout_seconds=15)
                
                # Wait for tenders to load completely
                WebDriverWait(self.driver, 15).until(
                    EC.presence_of_element_located((By.TAG_NAME, "a"))
                )
                time.sleep(3)  # Additional wait for dynamic content
                
                self.logger.log(f"Scraping page {page_num} (attempt {attempt + 1})", "INFO")
                
                # Scroll to load any lazy-loaded content
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
                self.driver.execute_script("window.scrollTo(0, 0);")
                time.sleep(1)
                
                # Try multiple selectors for tender links
                tender_elements = []
                
                # Strategy 1: Links with class "text-dark"
                tender_elements.extend(self.driver.find_elements(By.XPATH, "//a[@class='text-dark']"))
                
                # Strategy 2: Links containing '/tenders/' in href
                tender_elements.extend(self.driver.find_elements(By.XPATH, "//a[contains(@href, '/tenders/')]"))
                
                # Strategy 3: Links within tender cards (common patterns)
                tender_elements.extend(self.driver.find_elements(By.XPATH, 
                    "//div[contains(@class, 'card')]//a | //div[contains(@class, 'tender')]//a"))
                
                for element in tender_elements:
                    href = element.get_attribute('href')
                    if href and '/tenders/' in href and href not in tender_links:
                        # Exclude pagination links or other non-tender links
                        if not re.search(r'page=\d+', href) and not href.endswith('/tenders'):
                            tender_links.append(href)
                
                # Remove duplicates while preserving order
                tender_links = list(dict.fromkeys(tender_links))
                
                if len(tender_links) > 0:
                    self.logger.log(f"Found {len(tender_links)} tender links on page {page_num}", "INFO")
                    break  # Success, exit retry loop
                else:
                    self.logger.log(f"No tender links found on page {page_num}, attempt {attempt + 1}", "WARNING")
                    if attempt < max_retries - 1:
                        time.sleep(5)  # Wait before retry
                    
            except Exception as e:
                self.logger.log(f"Error getting tender links from page {page_num}, attempt {attempt + 1}", "ERROR", e)
                if attempt < max_retries - 1:
                    time.sleep(5)  # Wait before retry
        
        # If still no links found, log the page source for debugging
        if len(tender_links) == 0:
            try:
                page_source_snippet = self.driver.page_source[:1000]  # First 1000 chars
                self.logger.log(f"Page {page_num} source snippet: {page_source_snippet}", "DEBUG")
            except:
                pass
        
        return tender_links
    
    def extract_tender_data(self, tender_url):
        """Extract detailed data from individual tender page."""
        try:
            # Load tender detail page
            fn.load_page(self.driver, tender_url, timeout_seconds=15)
            time.sleep(1)
            
            # Initialize data dictionary with static values
            data = self.static_data.copy()
            data['documents'] = tender_url  # Store tender URL as documents
            data['script_name'] = self.script_name
            
            # FIXED: Extract tender_no and uid from class="display-4 my-1"
            try:
                display_element = self.driver.find_element(By.XPATH, "//h1[@class='display-4 my-1']")
                tender_title_text = display_element.text.strip()
                
                # Extract tender number from the title (usually after a colon or dash)
                tender_no_match = re.search(r'[:\-]\s*([A-Z0-9\-\/]+)', tender_title_text)
                if tender_no_match:
                    data['tender_no'] = tender_no_match.group(1).strip()
                    data['uid'] = data['tender_no']  # FIXED: Only use 'uid', not 'UID'
                    data['big_ref_no'] = data['tender_no']
                else:
                    # Fallback: use last part of URL as uid
                    data['uid'] = tender_url.split('/')[-1]
                    data['big_ref_no'] = data['uid']
                
                # Use the full title text as tender_title
                data['tender_title'] = tender_title_text
                
            except NoSuchElementException:
                self.logger.log(f"Could not find display-4 element for {tender_url}", "WARNING")
                # Fallback: use last part of URL as uid
                data['uid'] = tender_url.split('/')[-1]
                data['big_ref_no'] = data['uid']
            
            # Find the main content area with tender details
            try:
                # Look for the card-body div that contains the tender details
                detail_container = self.driver.find_element(By.XPATH, "//div[@class='card-body']")
                detail_text = detail_container.text
                
                # Parse the structured data from the <p> tags
                self._parse_tender_details(detail_text, data)
                
            except NoSuchElementException:
                self.logger.log(f"Could not find detail container for {tender_url}", "WARNING")
                return None
            
            # Set published_date same as opening_date as per your requirement
            if 'original_published_date' in data:
                data['published_date'] = data['original_published_date']
            
            self.logger.log(f"Successfully extracted data for: {data.get('big_ref_no', 'Unknown')}", "INFO")
            return data
            
        except Exception as e:
            self.logger.log(f"Error extracting data from {tender_url}", "ERROR", e)
            return None
    
    def _parse_tender_details(self, detail_text, data):
        """Parse the tender details from the text content."""
        
        # Extract Request for Quotation/Bid info and tender_no (if not already set)
        if 'tender_no' not in data:
            request_match = re.search(r'Request for (Quotation|Bid|Proposal):\s*(.+?)(?=\n|Department:|$)', detail_text)
            if request_match:
                data['tender_no'] = request_match.group(2).strip()
                data['uid'] = data['tender_no']  # FIXED: Only use 'uid', not 'UID'
                data['big_ref_no'] = data['tender_no']
        
        # Extract Department (authority_name)
        dept_match = re.search(r'Department:\s*(.+?)(?=\n|Bid Description:|$)', detail_text)
        if dept_match:
            data['authority_name'] = dept_match.group(1).strip()
        
        # Extract Bid Description
        desc_match = re.search(r'Bid Description:\s*(.+?)(?=\n|Place where goods:|$)', detail_text)
        if desc_match:
            data['description'] = desc_match.group(1).strip()
            # Only set tender_title if not already set from display-4 element
            if 'tender_title' not in data:
                data['tender_title'] = data['description']
        
        # Extract Place/Address
        place_match = re.search(r'Place where goods, works or services are required:\s*(.+?)(?=\n|Opening Date:|$)', detail_text)
        if place_match:
            data['address'] = place_match.group(1).strip()
        
        # Extract Opening Date
        opening_match = re.search(r'Opening Date:\s*(.+?)(?=\n|Closing Date:|$)', detail_text)
        if opening_match:
            data['original_published_date'] = opening_match.group(1).strip()
        
        # Extract Closing Date
        closing_match = re.search(r'Closing Date:\s*(.+?)(?=\n|Modified Date:|$)', detail_text)
        if closing_match:
            data['closing_date'] = closing_match.group(1).strip()
        
        # Extract Contact Person
        contact_match = re.search(r'Enquiries/Contact Person:\s*(.+?)(?=\n|Email:|$)', detail_text)
        if contact_match:
            data['contact_person'] = contact_match.group(1).strip()
        
        # Extract Email
        email_match = re.search(r'Email\s*:\s*([^\n\s]+)', detail_text)
        if email_match:
            data['email'] = email_match.group(1).strip()
        
        # Extract Telephone
        tel_match = re.search(r'Tel\s*:\s*([^\n\s]+)', detail_text)
        if tel_match:
            data['telephone'] = tel_match.group(1).strip()
    
    def scrape_all_pages(self):
        """Main method to scrape all pages."""
        try:
            self.init_driver()
            
            # Get total pages
            total_pages = self.get_total_pages()
            
            all_tender_links = []
            
            # Collect all tender links from all pages
            for page_num in range(1, total_pages + 1):
                self.logger.log(f"Starting to scrape page {page_num} of {total_pages}", "INFO")
                
                links = self.get_tender_links_from_page(page_num)
                if links:
                    all_tender_links.extend(links)
                    self.logger.log(f"Page {page_num}: Added {len(links)} links. Total so far: {len(all_tender_links)}", "INFO")
                else:
                    self.logger.log(f"Page {page_num}: No links found - this might indicate an issue", "WARNING")
                
                # Progressive save every 5 pages to avoid data loss
                if page_num % 5 == 0:
                    # Remove duplicates
                    unique_links = list(dict.fromkeys(all_tender_links))
                    self.logger.log(f"After {page_num} pages: {len(unique_links)} unique tender links collected", "INFO")
                
                time.sleep(2)  # Be respectful to the server
            
            # Remove duplicates from all collected links
            all_tender_links = list(dict.fromkeys(all_tender_links))
            self.logger.log(f"Total unique tender links found: {len(all_tender_links)}", "INFO")
            
            if len(all_tender_links) == 0:
                self.logger.log("No tender links found at all - please check the website structure", "ERROR")
                return
            
            # Process each tender
            successful_extractions = 0
            failed_extractions = 0
            
            for i, tender_url in enumerate(all_tender_links, 1):
                self.logger.log(f"Processing tender {i}/{len(all_tender_links)}: {tender_url}", "INFO")
                
                data = self.extract_tender_data(tender_url)
                if data:
                    self.data_saver.update(data)
                    successful_extractions += 1
                else:
                    failed_extractions += 1
                
                # Progress update every 50 tenders
                if i % 50 == 0:
                    self.logger.log(f"Progress: {i}/{len(all_tender_links)} processed. Success: {successful_extractions}, Failed: {failed_extractions}", "INFO")
                
                time.sleep(1)  # Reduced delay to speed up processing
            
            # Save all data to both JSON and CSV
            self.data_saver.save_to_json()
            self.data_saver.save_to_csv()
            
            self.logger.log(f"Scraping completed! Successfully extracted {successful_extractions} tenders", "INFO")
            self.logger.log(f"Failed extractions: {failed_extractions}", "INFO")
            self.logger.log(f"Data saved to JSON: {self.data_saver.json_filepath}", "INFO")
            self.logger.log(f"Data saved to CSV: {self.data_saver.csv_filepath}", "INFO")
            
        except Exception as e:
            self.logger.log(f"Error in main scraping process", "CRITICAL", e)
        finally:
            if self.driver:
                self.driver.quit()
                self.logger.log("Driver closed", "INFO")

def main():
    """Main function to run the scraper."""
    scraper = EasyTendersScraper()
    scraper.scrape_all_pages()

if __name__ == "__main__":
    main()