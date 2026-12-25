"""Manual public UI test. Run server at 127.0.0.1:8000, install Playwright/Chromium, then python tests/browser_public.py."""
from playwright.sync_api import sync_playwright, expect
from uuid import uuid4

with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={'width':1440,'height':900})
    errors=[]
    page.on('pageerror',lambda error: errors.append(str(error)))
    page.goto('http://127.0.0.1:8000/')
    expect(page.get_by_role('heading',name='Intelligence grounded in evidence.')).to_be_visible()
    page.locator('#faq summary').first.click()
    expect(page.locator('#faq details').first).to_have_attribute('open','')
    for width in (320,375,390,768,1024,1440,1920):
        page.set_viewport_size({'width':width,'height':900})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
    page.set_viewport_size({'width':390,'height':844})
    page.locator('.marketing-mobile summary').click()
    expect(page.locator('.marketing-menu')).to_be_visible()
    page.locator('.marketing-menu').get_by_role('button',name='Get started').click()
    expect(page.get_by_role('heading',name='Create your account')).to_be_visible()
    page.locator('[name=name]').fill('Public UI test')
    page.locator('[name=email]').fill(f'public-{uuid4().hex[:12]}@example.com')
    page.locator('[name=password]').fill('TestPassword!123')
    page.get_by_role('button',name='Show').click()
    expect(page.locator('[name=password]')).to_have_attribute('type','text')
    page.get_by_role('button',name='Hide').click()
    page.get_by_role('button',name='Create account').click()
    expect(page.get_by_role('heading',name='Explore your knowledge.')).to_be_visible(timeout=10000)
    assert not errors, errors
    browser.close()
