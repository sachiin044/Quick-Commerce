import asyncio
import json
import re
from playwright.async_api import async_playwright

PINCODE = "400076"

async def get_blinkit_price(search_query: str):
    """
    Scrapes Blinkit for a product and returns the price in JSON format.
    """
    async with async_playwright() as p:
        # Launch browser. Change headless=False if you want to see the browser window.
        browser = await p.chromium.launch(headless=True)
        
        # Set a standard user agent to avoid being blocked immediately
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 720}
        )
        page = await context.new_page()

        print(f"Searching Blinkit for '{search_query}'...")
        encoded_query = search_query.replace(" ", "%20")
        url = f"https://blinkit.com/s/?q={encoded_query}"
        
        result = {
            "platform": "blinkit",
            "product": search_query.lower(),
            "price": None
        }

        try:
            # Navigate to the homepage first to set location
            await page.goto("https://blinkit.com/", wait_until="domcontentloaded")
            await page.wait_for_timeout(5000)
            
            try:
                print(f"Attempting to set location to {PINCODE}...")
                
                # location button usually contains "Delivery"
                try:
                    location_btn = page.locator("text=/Delivery/i").first
                    await location_btn.click(timeout=3000)
                except:
                    pass

                # The autocomplete input for location
                search_input = page.locator("input[placeholder*='search' i], input[placeholder*='area' i], input[placeholder*='location' i]").first
                await search_input.wait_for(state="visible", timeout=5000)
                
                # Type the pin code
                await search_input.fill(PINCODE)
                await page.wait_for_timeout(3000) # Wait for suggestions to load
                
                # Click the suggestion
                await page.locator(f"text='{PINCODE}'").first.click()
                print("Location set successfully.")
                await page.wait_for_timeout(3000) # Wait for the new location to be applied
                
            except Exception as e:
                print(f"Location setting skipped or failed. It might already be set. Error: {e}")

            # Navigate to the search page
            await page.goto(url, wait_until="networkidle")
            
            # Wait for content to render
            await page.wait_for_timeout(5000)

            # We use a robust javascript injection to find product cards based on length and content
            # This avoids nested div duplication in Playwright locators
            print("Finding products...")
            script = """
            () => {
                let cards = Array.from(document.querySelectorAll('div')).filter(el => {
                    let text = el.innerText || "";
                    // A valid card isn't too long, contains ADD, and has a rupee symbol
                    // Also ensure it has children to avoid matching tiny elements alone
                    return text.includes('ADD') && text.includes('₹') && text.length < 300 && text.length > 20;
                });
                return cards.map(c => c.innerText);
            }
            """
            card_texts = await page.evaluate(script)
            
            best_match_price = None
            search_terms = [t.lower() for t in search_query.split() if len(t) > 2]
            
            for text in card_texts:
                # Check for price
                prices = re.findall(r'₹(\d+)', text)
                if prices:
                    # Very basic check: does the card have at least one meaningful word from our query?
                    # Or if it's the very first search result, it's highly likely to be the correct one on Blinkit.
                    text_lower = text.lower()
                    if not search_terms or any(term in text_lower for term in search_terms):
                        best_match_price = int(prices[0])
                        break 
            
            if best_match_price is not None:
                result["price"] = best_match_price
            else:
                print("Warning: Could not extract price from the found elements.")
                
        except Exception as e:
            print(f"An error occurred during scraping: {e}")
            
        finally:
            await browser.close()
            
        return result

async def get_zepto_price(search_query: str):
    """
    Scrapes Zepto for a product and returns the price in JSON format.
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 720}
        )
        page = await context.new_page()

        print(f"Searching Zepto for '{search_query}'...")
        encoded_query = search_query.replace(" ", "%20")
        url = f"https://www.zeptonow.com/search?q={encoded_query}"
        
        result = {
            "platform": "zepto",
            "product": search_query.lower(),
            "price": None
        }

        try:
            # Navigate to the homepage first to set location
            await page.goto("https://www.zeptonow.com/", wait_until="domcontentloaded")
            await page.wait_for_timeout(10000)
            
            try:
                print(f"Attempting to set location to {PINCODE} on Zepto...")
                
                # Zepto location modal typically appears on click or is already open
                try:
                    # Find the location button
                    btn = page.locator("text=/select location|deliver to|location|address/i").first
                    await btn.click(timeout=10000, force=True)
                    await page.wait_for_timeout(10000)
                except Exception as e:
                    print(f"Failed clicking Zepto open location: {e}")

                # Broaden the input locator to use Playwright's role and visibility
                try:
                    # Wait for at least one textbox to be visible
                    await page.get_by_role("textbox").first.wait_for(state="visible", timeout=5000)
                except:
                    pass
                
                inputs = await page.get_by_role("textbox").all()
                target_input = None
                for inp in reversed(inputs):
                    if await inp.is_visible():
                        target_input = inp
                        break
                        
                if not target_input:
                    # fallback to any input 
                    target_input = page.locator("input").last
                    
                await target_input.fill(PINCODE, force=True)
                await page.wait_for_timeout(10000) # Wait for suggestions to load
                
                # Click the suggestion
                await page.locator(f"text='{PINCODE}'").first.click(timeout=10000, force=True)
                print("Zepto Location set successfully.")
                await page.wait_for_timeout(10000) # Wait for the new location to be applied
                
            except Exception as e:
                print(f"Zepto location setting skipped or failed. Error: {e}")

            print("Typing search query organically on Zepto...")
            try:
                # Click the dummy search bar
                search_btn = page.locator("text=/Search for/i").first
                await search_btn.click(timeout=10000, force=True)
                await page.wait_for_timeout(2000)
                
                # Type organically into whatever is focused
                await page.keyboard.type(search_query)
                await page.wait_for_timeout(1000)
                await page.keyboard.press("Enter")
                await page.wait_for_timeout(10000)
            except Exception as e:
                print(f"Failed to use search box organically on Zepto: {e}. Falling back to URL navigation.")
                await page.goto(url, wait_until="domcontentloaded")
                await page.wait_for_timeout(10000)

            print("Finding products on Zepto...")
            script = """
            () => {
                let cards = Array.from(document.querySelectorAll('a')).filter(el => {
                    let text = el.innerText || "";
                    // A valid card isn't too long, contains Add, and has a rupee symbol
                    return text.toLowerCase().includes('add') && text.includes('₹') && text.length < 300 && text.length > 10;
                });
                return cards.map(c => c.innerText);
            }
            """
            card_texts = await page.evaluate(script)
            
            best_match_price = None
            search_terms = [t.lower() for t in search_query.split() if len(t) > 2]
            
            for text in card_texts:
                prices = re.findall(r'₹(\d+)', text)
                if prices:
                    text_lower = text.lower()
                    if not search_terms or any(term in text_lower for term in search_terms):
                        best_match_price = int(prices[0])
                        break 
            
            if best_match_price is not None:
                result["price"] = best_match_price
            else:
                print("Warning: Could not extract price from Zepto. It might not be serviceable in this area.")
                
        except Exception as e:
            print(f"An error occurred during Zepto scraping: {e}")
            
        finally:
            await browser.close()
            
        return result

async def get_instamart_price(search_query: str):
    """
    Scrapes Swiggy Instamart for a product and returns the price in JSON format.
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 720}
        )
        page = await context.new_page()

        print(f"Searching Instamart for '{search_query}'...")
        encoded_query = search_query.replace(" ", "%20")
        url = f"https://www.swiggy.com/instamart/search?custom_back=true&query={encoded_query}"
        
        result = {
            "platform": "instamart",
            "product": search_query.lower(),
            "price": None
        }

        try:
            await page.goto("https://www.swiggy.com/instamart", wait_until="domcontentloaded")
            await page.wait_for_timeout(10000)
            
            try:
                print(f"Attempting to set location to {PINCODE} on Instamart...")
                
                # Check if the modal is already open by looking for a visible textbox
                modal_open = False
                try:
                    await page.get_by_role("textbox").first.wait_for(state="visible", timeout=3000)
                    modal_open = True
                except:
                    pass

                if not modal_open:
                    try:
                        btn = page.locator("text=/select location|deliver to|setup|location/i").first
                        await btn.click(timeout=10000, force=True)
                        await page.wait_for_timeout(10000)
                    except Exception as e:
                        print(f"Failed clicking Instamart open location: {e}")
                
                # Use robust JS injection to find the input and set its value, bypassing React/Playwright quirks
                success = await page.evaluate(f'''
                    () => {{
                        let inputs = Array.from(document.querySelectorAll('input')).reverse();
                        let target = inputs.find(i => i.getBoundingClientRect().width > 0);
                        if (target) {{
                            target.value = '{PINCODE}';
                            target.dispatchEvent(new Event('input', {{ bubbles: true }}));
                            target.dispatchEvent(new Event('change', {{ bubbles: true }}));
                            return true;
                        }}
                        return false;
                    }}
                ''')
                
                if success:
                    await page.wait_for_timeout(10000) 
                    # Instamart dropdown logic is a bit different, but usually clicking the first text='PINCODE' or similar works
                    await page.locator(f"text='{PINCODE}'").first.click(timeout=10000, force=True)
                    print("Instamart Location set successfully.")
                    await page.wait_for_timeout(10000)
                else:
                    raise Exception("JS could not find a visible input element to fill on Instamart")
                
            except Exception as e:
                print(f"Instamart location setting skipped or failed. Error: {e}")

            print("Typing search query organically on Instamart...")
            try:
                # Click the dummy search bar
                search_btn = page.locator("text=/Search for/i").first
                await search_btn.click(timeout=10000, force=True)
                await page.wait_for_timeout(2000)
                
                # Type organically into whatever is focused
                await page.keyboard.type(search_query)
                await page.wait_for_timeout(1000)
                await page.keyboard.press("Enter")
                await page.wait_for_timeout(10000)
            except Exception as e:
                print(f"Failed to use search box organically on Instamart: {e}. Falling back to URL navigation.")
                await page.goto(url, wait_until="domcontentloaded")
                await page.wait_for_timeout(10000)

            print("Finding products on Instamart...")
            script = """
            () => {
                let cards = Array.from(document.querySelectorAll('div, a')).filter(el => {
                    let text = el.innerText || "";
                    return text.toLowerCase().includes('add') && text.includes('₹') && text.length < 300 && text.length > 10;
                });
                return cards.map(c => c.innerText);
            }
            """
            card_texts = await page.evaluate(script)
            
            best_match_price = None
            search_terms = [t.lower() for t in search_query.split() if len(t) > 2]
            
            for text in card_texts:
                prices = re.findall(r'₹(\d+)', text)
                if prices:
                    text_lower = text.lower()
                    if not search_terms or any(term in text_lower for term in search_terms):
                        best_match_price = int(prices[0])
                        break 
            
            if best_match_price is not None:
                result["price"] = best_match_price
            else:
                print("Warning: Could not extract price from Instamart.")
                
        except Exception as e:
            print(f"An error occurred during Instamart scraping: {e}")
            
        finally:
            await browser.close()
            
        return result

async def get_smart_bazaar_price(search_query: str):
    """
    Scrapes Reliance Smart Bazaar (JioMart) for a product and returns the price in JSON format.
    """
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        # Grant geolocation permissions to automatically handle the browser's location popup
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 720},
            permissions=['geolocation']
        )
        page = await context.new_page()

        print(f"Searching Reliance Smart Bazaar (JioMart) for '{search_query}'...")
        
        result = {
            "platform": "smart_bazaar",
            "product": search_query.lower(),
            "price": None
        }

        try:
            await page.goto("https://www.jiomart.com/", wait_until="domcontentloaded")
            await page.wait_for_timeout(10000)
            
            try:
                print(f"Attempting to set location to {PINCODE} on Smart Bazaar...")
                
                # Wait for the "Enable Location Services" modal
                manual_loc_btn = page.get_by_text("Select Location Manually").first
                await manual_loc_btn.wait_for(state="visible", timeout=15000)
                await manual_loc_btn.click(force=True)
                await page.wait_for_timeout(2000)
                
                # A pincode input should appear
                script = f"""
                () => {{
                    let inputs = document.querySelectorAll('input');
                    let target = Array.from(inputs).find(i => i.placeholder && i.placeholder.toLowerCase().includes('area'));
                    if (target) {{
                        target.focus();
                        target.value = '{PINCODE}';
                        target.dispatchEvent(new Event('input', {{bubbles: true}}));
                        target.dispatchEvent(new Event('change', {{bubbles: true}}));
                        return true;
                    }}
                    return false;
                }}
                """
                await page.evaluate(script)
                await page.wait_for_timeout(3000)
                
                # The autocomplete dropdown should appear
                await page.keyboard.press("ArrowDown")
                await page.wait_for_timeout(500)
                await page.keyboard.press("Enter")
                await page.wait_for_timeout(3000)
                
                confirm_btn = page.get_by_text("Confirm Location").first
                await confirm_btn.click(force=True)
                
            except Exception as e:
                print(f"Smart Bazaar location setting skipped or failed. Error: {e}")

            print("Navigating to search URL directly on Smart Bazaar...")
            try:
                from urllib.parse import quote
                encoded_query = quote(search_query)
                search_url = f"https://www.jiomart.com/search/{encoded_query}"
                await page.goto(search_url, wait_until="domcontentloaded")
                await page.wait_for_timeout(5000)
                
            except Exception as e:
                print(f"Failed to navigate to search URL on Smart Bazaar: {e}.")

            print("Finding products on Smart Bazaar...")
            # We fetch the first product card on the results page or PDP
            script = """
            () => {
                // If it navigated to a single product page, the price might be huge and clear
                let pdp_price = document.querySelector('.product-price, .jm-heading-s');
                if (pdp_price && pdp_price.innerText.includes('₹')) {
                    return [pdp_price.parentElement.innerText];
                }
            
                // Otherwise look for product cards on search results
                let cards = Array.from(document.querySelectorAll('div, a, li')).filter(el => {
                    let text = el.innerText || "";
                    // JioMart uses "Add" or "Add to Cart" and the rupee symbol
                    return text.toLowerCase().includes('add') && text.includes('₹') && text.length < 400 && text.length > 20;
                });
                return cards.map(c => c.innerText);
            }
            """
            card_texts = await page.evaluate(script)
            
            best_match_price = None
            search_terms = [t.lower() for t in search_query.split() if len(t) > 2]
            
            for text in card_texts:
                prices = re.findall(r'₹(\d+)', text.replace(',', ''))
                if prices:
                    text_lower = text.lower()
                    if not search_terms or any(term in text_lower for term in search_terms):
                        best_match_price = int(prices[0])
                        break 
            
            if best_match_price is not None:
                result["price"] = best_match_price
            else:
                print("Warning: Could not extract price from Smart Bazaar.")
                
        except Exception as e:
            print(f"An error occurred during Smart Bazaar scraping: {e}")
            
        finally:
            await browser.close()
            
        return result

if __name__ == "__main__":
    # The product we want to search for
    target_product = "Amul Taaza Homogenised Toned Milk (Tetra Pack)"
    
    async def main():
        blinkit_result = await get_blinkit_price(target_product)
        print("-" * 20)
        zepto_result = await get_zepto_price(target_product)
        print("-" * 20)
        instamart_result = await get_instamart_price(target_product)
        print("-" * 20)
        smart_bazaar_result = await get_smart_bazaar_price(target_product)
        
        # Print the output in the requested JSON format
        print("\n--- JSON Result ---")
        print(json.dumps([blinkit_result, zepto_result, instamart_result, smart_bazaar_result], indent=2))
        
    # Run the async scraper
    asyncio.run(main())
