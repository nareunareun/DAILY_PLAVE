// Read the public List view, including replay links added after a broadcast.
const { chromium } = require('playwright');
const fs = require('node:fs/promises');

async function collect(page) {
  await page.goto('https://plave.global/schedule', {waitUntil:'domcontentloaded'});
  await page.getByText('List', {exact:true}).filter({visible:true}).first().click();
  const readMonth = async offset => {
    const now = new Date();
    const [year, month] = new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Seoul'}).format(now).split('-').map(Number);
    const start = new Date(Date.UTC(year,month-1+offset,1));
    const label = start.getUTCFullYear()+'년 '+(start.getUTCMonth()+1)+'월';
    await page.getByText(label,{exact:true}).filter({visible:true}).first().waitFor();
    const day = new RegExp('^'+(start.getUTCMonth()+1)+'월 +[0-9]+일');
    try {
      await page.getByText(day).filter({visible:true}).first().waitFor({timeout:15000});
    } catch (error) {
      if(offset && error.name==='TimeoutError') return [];
      throw error;
    }
    return page.evaluate(() => {
      const month = document.body.innerText.match(/(\d{4})년\s*(\d+)월/);
      const result = [];
      let date;
      for (const el of document.querySelectorAll('body *')) {
        if (!el.getClientRects().length) continue;
        const label = el.textContent.trim();
        const day = label.match(/^(\d+)월\s*(\d+)일\s*\(.\)$/);
        if (day) date = null;
        if (day && +day[1] === +month[2]) {
          date = [month[1], day[1].padStart(2,'0'), day[2].padStart(2,'0')].join('-');
        }
        if (!date || el.tagName !== 'P') continue;
        const block = el.parentElement.parentElement;
        const parts = block.innerText.split('\n').map(x=>x.trim()).filter(Boolean);
        if (!/^(LIVE|CONTENT|MEDIA|RELEASE|EVENT|SPECIAL|ANNIVERSARY)$/i.test(parts[0])) continue;
        const type = parts[0].toUpperCase();
        const time = type === 'ANNIVERSARY' && parts[1] === label ? '종일' : parts[1];
        result.push({date, type, time, title:label,
                     url:block.querySelector('a[href]')?.href || ''});
      }
      return result;
    });
  };
  const rows = await readMonth(0);
  if (!rows.length) throw Error("Empty current month");
  await page.getByRole('button',{name:'Next',exact:true}).click();
  rows.push(...await readMonth(1));
  if (!rows.length || rows.some(r=>!r.title || !/^((?:[01]\d|2[0-3]):[0-5]\d|종일|All Day)$/.test(r.time)))
    throw Error('Check schedule list layout: '+JSON.stringify(rows.map(r=>[r.date,r.time,r.title.slice(0,15)])));
  await fs.writeFile(process.argv[2] || require('node:path').join(__dirname, 'site', 'schedule.json'), JSON.stringify(rows,null,2)+'\n');
  console.log('Calendar entries:',rows.length);
}

(async()=>{
  const browser=await chromium.launch(process.env.USE_CHROME ? {channel:'chrome'} : {});
  try {await collect(await browser.newPage({locale:'ko-KR',timezoneId:'Asia/Seoul'}));}
  finally {await browser.close();}
})();
