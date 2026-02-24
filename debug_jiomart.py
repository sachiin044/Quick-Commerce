import asyncio
from playwright.async_api import async_playwright

PINCODE = "400076"

async def test_evaluate():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            viewport={"width": 1280, "height": 720},
            permissions=['geolocation']
        )
        page = await context.new_page()
        await page.goto("https://www.jiomart.com/", wait_until="domcontentloaded")
        await page.wait_for_timeout(5000)
        
        try:
            # Modal 1: Enable Location
            btn = page.get_by_text("Select Location Manually").first
            await btn.click(force=True)
            await page.wait_for_timeout(2000)
            
            # Use evaluate to find and fill the input
            print("Running JS injection to fill the input...")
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
            success = await page.evaluate(script)
            print(f"JS fill success: {success}")
            await page.wait_for_timeout(2000)
            await page.screenshot(path="jiomart_js_typed.png")
            
            print("Pressing ArrowDown & Enter via evaluate...")
            await page.keyboard.press("ArrowDown")
            await page.wait_for_timeout(500)
            await page.keyboard.press("Enter")
            await page.wait_for_timeout(3000)
            await page.screenshot(path="jiomart_js_applied.png")
            
        except Exception as e:
            print(f"Error: {e}")
            
        await browser.close()

if __name__ == "__main__":
    asyncio.run(test_evaluate())
