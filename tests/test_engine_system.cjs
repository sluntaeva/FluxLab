// Run with Node.js and Playwright installed: node tests/test_engine_system.cjs
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const html=process.argv[2]||path.resolve(__dirname,'..','FluxLab.html');
(async()=>{
 const browser=await chromium.launch({headless:true});
 const page=await browser.newPage({acceptDownloads:true});
 const errors=[];page.on('pageerror',err=>errors.push(err.message));
 try{
  await page.goto('file:///'+path.resolve(html).replace(/\\/g,'/'));
  const state=()=>page.evaluate(()=>({cfg:engineSystem.cfg,perf:engineSystem.performance,revision:engineSystem.revision,
   selected:engineSystem.selected,form:{bore:+$('i49').value,stroke:+$('i50').value,rpm:+$('i8').value},error:$('error').textContent}));
  const initial=await state();assert.equal(initial.cfg.rpm,5700);assert.equal(initial.cfg.stroke,77);
  assert.ok(initial.perf.power>0);assert.ok(initial.perf.fuelRate>0);
  const constantPressure=await page.evaluate(()=>{
   const c=engineSystem.cfg,t=range(720).map(()=>c.phases.map(()=>({p:.1,heat:0,fuel:0,cooling:0})));
   return cyclePerformance(c,t).indicated;
  });
  assert.ok(Math.abs(constantPressure)<1e-10,'Uniform pressure must do zero net work over a closed cycle');
  await page.locator('#boreLab').fill('85');await page.locator('#boreLab').dispatchEvent('input');
  await page.waitForFunction(()=>engineSystem.cfg.bore===85);
  assert.equal((await state()).form.bore,85);
  await page.locator('#rpmLab').evaluate(e=>{e.value='4100';e.dispatchEvent(new Event('input',{bubbles:true}))});
  await page.waitForFunction(()=>engineSystem.cfg.rpm===4100);
  assert.equal((await state()).form.rpm,4100);
  // Switching away before the debounce expires must still commit the last edit.
  await page.locator('#throwLab').evaluate(e=>{e.value='90';e.dispatchEvent(new Event('input',{bubbles:true}));$('leaveLab').click()});
  assert.equal((await state()).cfg.stroke,90);
  await page.locator('#i49').fill('84');await page.locator('#form button[type=submit]').click();
  assert.equal((await state()).cfg.bore,84);assert.equal(await page.locator('#boreLab').inputValue(),'84');
  // Failed validation retains the last committed configuration and thermal results.
  const valid=await state();
  await page.locator('#i9').fill('1');await page.locator('#form button[type=submit]').click();
  assert.equal((await state()).revision,valid.revision);assert.equal((await state()).cfg.compression,valid.cfg.compression);
  await page.locator('#i9').fill('10.9');await page.locator('#form button[type=submit]').click();
  // Graphs, model and workbook use the exact same sampled cylinder cycle.
  const consistency=await page.evaluate(()=>{
   chosen=engineSystem.selected=2;
   const a=190,s=cylinderState(a),cfg=engineSystem.cfg;
   const expected=engineSystem.table[(a+cfg.phases[chosen])%720][chosen];
   const sheets=exportTables();
   tab=6;draw();
   return {p:s.p,expected:expected.p,n:sheets.length,operating:sheets.some(s=>s[0]==='Рабочий режим 0D'),
    finiteSVG:!$('charts').innerHTML.includes('NaN')&&!$('charts').innerHTML.includes('Infinity')};
  });
  assert.equal(consistency.p,consistency.expected);assert.equal(consistency.n,8);assert.ok(consistency.operating&&consistency.finiteSVG);
  await page.locator('#enterLab').click();
  await page.locator('#doseLab').evaluate(e=>{e.value='0';e.dispatchEvent(new Event('input',{bubbles:true}))});
  await page.waitForFunction(()=>engineSystem.cfg.load===0);
  let zero=await state();assert.equal(zero.perf.fuelRate,0);assert.ok(zero.perf.power<0);assert.equal(zero.perf.efficiency,null);
  await page.locator('#layoutLab').selectOption('8');
  let diesel=await state();assert.equal(diesel.cfg.ci,true);assert.equal(diesel.cfg.phases.length,8);
  assert.equal(diesel.cfg.bore,diesel.form.bore);assert.equal(diesel.cfg.stroke,diesel.form.stroke);
  assert.equal(diesel.cfg.heatingValue,42.5e6);
  await page.locator('#shaftType').selectOption('1');assert.deepEqual((await state()).cfg.phases,[0,180,540,360,90,270,630,450]);
  await page.locator('#layoutLab').selectOption('6');assert.equal((await state()).cfg.phases.length,6);
  await page.locator('#layoutLab').selectOption('4');
  await page.locator('#doseLab').evaluate(e=>{e.value='90';e.dispatchEvent(new Event('input',{bubbles:true}))});
  await page.waitForFunction(()=>engineSystem.cfg.load===.9);
  await page.locator('#flowMode').click();
  await page.locator('#fieldMode').selectOption('curl');await page.locator('#solidMode').click();
  // A small real background LES run exercises worker serialization and shared BC.
  await page.locator('#meshLES').selectOption('12',{force:true});
  await page.locator('#selectLES').click();
  await page.waitForFunction(()=>!$('saveLES').disabled,{},{timeout:180000});
  assert.ok(!(await page.locator('#statusLES').textContent()).includes('остановлен'));
  await page.locator('#rpmLab').evaluate(e=>{e.value='3000';e.dispatchEvent(new Event('input',{bubbles:true}))});
  await page.waitForFunction(()=>engineSystem.cfg.rpm===3000);
  assert.equal(await page.locator('#saveLES').isDisabled(),true);
  // Also cancel a running worker; it must not republish a stale field.
  await page.locator('#goLES').click();await page.locator('#abortLES').click();
  assert.equal(await page.locator('#saveLES').isDisabled(),true);
  await page.locator('#gridRx').selectOption('8',{force:true});
  await page.locator('#selectRx').click();
  await page.waitForFunction(()=>!$('csvRx').disabled,{},{timeout:180000});
  assert.ok(!(await page.locator('#statusLES').textContent()).includes('остановлен'));
  const csvDownload=page.waitForEvent('download');await page.locator('#csvRx').click();
  const csv=fs.readFileSync(await (await csvDownload).path(),'utf8');
  assert.ok(csv.startsWith('engine_revision,cylinder,bore_mm,stroke_mm,rpm,'));
  assert.equal(+csv.split('\n')[1].split(',')[0],(await state()).revision);
  assert.ok(!csv.includes('NaN'));assert.ok(!csv.includes('Infinity'));
  await page.locator('#solidMode').click();await page.locator('#leaveLab').click();
  for(let i=0;i<10;i++){
   await page.locator('#car').selectOption(String(i));
   const v=await state();assert.equal(v.error,'');assert.equal(v.cfg.ci,i>=5);
   assert.ok(Number.isFinite(v.perf.power));assert.equal(v.cfg.bore,v.form.bore);
  }
  await page.locator('#car').selectOption('2');
  await page.locator('#i10').fill('3');await page.locator('#form button[type=submit]').click();
  assert.equal((await state()).cfg.phases.length,3);assert.ok(Number.isFinite((await state()).perf.power));
  const download=page.waitForEvent('download');await page.locator('#excel').click();
  const book=await download;const bytes=fs.readFileSync(await book.path());
  assert.equal(bytes.subarray(0,2).toString(),'PK');
  await page.evaluate(()=>{tab=5;draw()});await page.waitForTimeout(100);
  assert.equal(errors.length,0,errors.join('\n'));
  console.log('PASS: shared configuration, two-way edits, atomic validation, cycle/export consistency, zero fuel, diesel layouts, LES execution/cancellation/invalidation, all prototypes, XLSX and 3D.');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)});
