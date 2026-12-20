// Read the public List view, including replay links added after a broadcast.
const { chromium } = require('playwright');
const fs = require('node:fs/promises');

async function collect(page) {
  await page.goto('https://plave.global/schedule', {waitUntil:'domcontentloaded'});
  await page.getByText('List', {exact:true}).filter({visible:true}).first().click();
  await page.locator('p:visible').filter({hasText:/PLAVE|LIVE|💙|💜|🩷|❤️|🖤/}).first().waitFor();
  const rows = await page.evaluate(() => {
    const month = document.body.innerText.match(/(\d{4})년\s*(\d+)월/);
    const result = [];
    let date;
    for (const el of document.querySelectorAll('body *')) {
      if (!el.getClientRects().length) continue;
      const label = el.textContent.trim();
      const day = label.match(/^(\d+)월\s*(\d+)일\s*\(.\)$/);
      if (day && day[1] === month[2]) {
        date = [month[1], day[1].padStart(2,'0'), day[2].padStart(2,'0')].join('-');
      }
      if (!date || el.tagName !== 'P') continue;
      const block = el.parentElement.parentElement;
      const parts = block.innerText.split('\n').filter(Boolean);
      if (!/^(LIVE|CONTENT|MEDIA|RELEASE|EVENT|SPECIAL|ANNIVERSARY)$/i.test(parts[0])) continue;
      result.push({date, type:parts[0].toUpperCase(), time:parts[1], title:label,
                   url:block.querySelector('a[href]')?.href || ''});
    }
    return result;
  });
  if (!rows.length || rows.some(r=>!r.title || !/^(\d\d:\d\d|종일|All Day)$/.test(r.time)))
    throw Error('Check schedule list layout: '+JSON.stringify(rows.slice(0,2)));
  await fs.writeFile('schedule.json', JSON.stringify(rows,null,2)+'\n');
  console.log('Calendar entries:',rows.length);
}

(async()=>{
  const browser=await chromium.launch(process.env.USE_CHROME ? {channel:'chrome'} : {});
  try {await collect(await browser.newPage({locale:'ko-KR',timezoneId:'Asia/Seoul'}));}
  finally {await browser.close();}
})();
