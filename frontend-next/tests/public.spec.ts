import {test,expect} from '@playwright/test';
test('public landing and registration controls',async({page})=>{
 await page.route('**/api/v1/auth/me',r=>r.fulfill({status:401,body:'{}'}));
 await page.goto('/');await expect(page.getByRole('heading',{name:'Intelligence grounded in evidence.'})).toBeVisible();
 await page.locator('#faq summary').first().click();
 await expect(page.getByText('Yes. Default evidence search', {exact:false})).toBeVisible();
 await page.getByRole('link',{name:'Start researching'}).first().click();await expect(page.getByRole('heading',{name:'Create your account'})).toBeVisible();
 await page.getByLabel('Password',{exact:true}).fill('TestPassword!123');await page.getByRole('button',{name:'Show'}).click();await expect(page.getByLabel('Password',{exact:true})).toHaveAttribute('type','text');
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy();
});
