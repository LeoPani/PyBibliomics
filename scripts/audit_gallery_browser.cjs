/* Real save click -> HTTP gallery -> reopen the self-contained file offline. */
const fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
(async()=>{
 const config=JSON.parse(fs.readFileSync(process.argv[2])),out=path.resolve(process.argv[3]);
 fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({headless:true,executablePath:process.env.BLICSA_BROWSER});
 const context=await browser.newContext({viewport:{width:1200,height:800},reducedMotion:'reduce'});
 const results={cases:[],errors:[]};
 try{
  for(const [language,expected] of Object.entries(config.cases))for(const mode of ['network','overlay','density']){
   const page=await context.newPage(),errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.goto(`${config.origin}/${language}/assets/map_template.html`);
   await page.waitForFunction(n=>graph&&sigmaInstance&&graph.order===n,expected.nodes);
   await page.locator('#gallery-save-btn').waitFor();
   await page.locator('#tab-'+mode).click();
   await page.locator('#size-by').selectOption('strength');
   if(mode==='overlay')await page.locator('#overlay-metric').selectOption('avg_citations');
   if(mode==='density'){
    await page.locator('#density-radius').press('Home');
    for(let i=0;i<11;i++)await page.locator('#density-radius').press('ArrowRight');
   }
   await page.locator('#tl-scrub').press('ArrowLeft');
   await page.locator('.cluster-item').last().click();
   const box=await page.locator('#container').boundingBox();
   await page.mouse.move(box.x+25,box.y+25);await page.mouse.down();
   await page.mouse.move(box.x+60,box.y+45,{steps:5});await page.mouse.up();
   await page.mouse.wheel(0,-120);await page.waitForTimeout(350);
   if(mode==='overlay'){
    await page.locator('#search').fill('C1');
    await page.waitForTimeout(350);
   }
   if(mode==='density'){
    // Node picking belongs to the network canvas; preserve that isolation in density.
    await page.locator('#tab-network').click();
    const point=await page.evaluate(()=>sigmaInstance.graphToViewport(graph.getNodeAttributes('C1')));
    await page.mouse.dblclick(point.x+box.x,point.y+box.y);
    await page.waitForTimeout(350);
    if(await page.evaluate(()=>state.isolatedCluster)===null)throw Error('Double-click did not isolate a cluster');
    await page.locator('#tab-density').click();
   }
   const name=`${language} ${mode} · ação " & <b>`;
   await page.locator('#gallery-name').fill(name);
   const expectedState=await page.evaluate(()=>({view:captureGalleryView(),
      weights:graph.mapEdges((e,a,s,t)=>[s,t,a.weight]).sort(),positions:graph.mapNodes((n,a)=>[n,a.x,a.y]).sort()}));
   const before=fs.existsSync(config.reports)?fs.readdirSync(config.reports).filter(n=>n.endsWith('.html')).length:0;
   if(language==='pt_BR'&&mode==='network'){
    // Simulate a reply lost after the successful write; retry must not duplicate.
    await page.route('**/api/gallery',async route=>{await route.fetch();await route.abort();});
    await page.locator('#gallery-save-btn').click();
    await page.waitForFunction(()=>!document.getElementById('gallery-save-btn').disabled);
    await page.screenshot({path:path.join(out,'retry-message.png')});
    await page.unroute('**/api/gallery');
   }
   const responsePromise=page.waitForResponse(r=>r.url()===config.origin+'/api/gallery');
   await page.locator('#gallery-save-btn').click();
   const response=await responsePromise,result=await response.json();
   if(response.status()!==200||!result.ok)throw Error(`${language}/${mode}: save failed ${JSON.stringify(result)}`);
   await page.waitForFunction(()=>!document.getElementById('gallery-save-btn').disabled);
   await page.screenshot({path:path.join(out,`${language}-${mode}-saved.png`)});
   // A second click with the unchanged view is a retry, not a second file.
   const retryResponse=page.waitForResponse(r=>r.url()===config.origin+'/api/gallery');
   await page.locator('#gallery-save-btn').click();await retryResponse;
   const after=fs.readdirSync(config.reports).filter(n=>n.endsWith('.html')).length;
   if(after!==before+1)throw Error(`${language}/${mode}: duplicate or missing saved map`);
   const reopened=await context.newPage(),networkRequests=[];
   reopened.on('pageerror',e=>errors.push(e.message));
   await reopened.route('**/*',route=>{
    if(/^https?:/.test(route.request().url())){networkRequests.push(route.request().url());route.abort();}
    else route.continue();
   });
   await reopened.goto(pathToFileURL(path.join(config.reports,result.filename)).href);
   await reopened.waitForFunction(n=>graph&&sigmaInstance&&graph.order===n,expected.nodes);
   await reopened.waitForTimeout(250);
   const actual=await reopened.evaluate(()=>({view:captureGalleryView(),
     weights:graph.mapEdges((e,a,s,t)=>[s,t,a.weight]).sort(),positions:graph.mapNodes((n,a)=>[n,a.x,a.y]).sort()}));
   if(JSON.stringify(actual)!==JSON.stringify(expectedState))throw Error(`${language}/${mode}: saved view or scientific data changed`);
   if(networkRequests.length)throw Error(`${language}/${mode}: offline file made network requests`);
   if(!(await reopened.locator('#gallery-controls').isHidden()))throw Error('Saved file leaked a live save capability');
   await reopened.screenshot({path:path.join(out,`${language}-${mode}-reopened.png`)});
   if(errors.length)throw Error(errors.join('; '));
   results.cases.push({language,mode,filename:result.filename,view:actual.view,weights_preserved:true,positions_preserved:true,offline:true,passed:true});
   await reopened.close();await page.close();
  }
 }catch(error){results.errors.push(error.stack);}
 finally{fs.writeFileSync(path.join(out,'results.json'),JSON.stringify(results,null,2));await browser.close();}
 if(results.errors.length)process.exitCode=1;
})();
