import asyncio
from playwright.async_api import async_playwright

async def debug_sites():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            viewport={"width": 1280, "height": 720}
        )
        
        # Debug Zepto
        page = await context.new_page()
        print("Loading Zepto...")
        await page.goto("https://www.zeptonow.com/", wait_until="domcontentloaded")
        await page.wait_for_timeout(5000)
        await page.screenshot(path="zepto_debug.png")
        
        # Dump header or body
        html = await page.evaluate("() => document.body.innerHTML")
        with open("zepto_body.html", "w", encoding="utf-8") as f:
            f.write(html)
            
        # Debug Instamart
        page2 = await context.new_page()
        print("Loading Instamart...")
        await page2.goto("https://www.swiggy.com/instamart", wait_until="domcontentloaded")
        await page2.wait_for_timeout(5000)
        await page2.screenshot(path="instamart_debug.png")
        
        html2 = await page2.evaluate("() => document.body.innerHTML")
        with open("instamart_body.html", "w", encoding="utf-8") as f:
            f.write(html2)
            
        await browser.close()
        print("Debug data saved.")

if __name__ == "__main__":
    asyncio.run(debug_sites())
