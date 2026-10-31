const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const {chromium} = require('playwright');

(async () => {
 const root = path.resolve(process.argv[2]), out = path.resolve(process.argv[3]);
 fs.mkdirSync(out,{recursive:true});
 const manifest=JSON.parse(fs.readFileSync(path.join(root,'manifest.json')));
 const server=http.createServer((request,response)=>{
  const file=path.resolve(root,'.'+new URL(request.url,'http://localhost').pathname);
  if(!file.startsWith(root+path.sep)){response.writeHead(403).end();return;}
  fs.readFile(file,(error,data)=>{
   if(error){response.writeHead(404).end();return;}
   response.setHeader('Content-Type',({'.html':'text/html','.json':'application/json','.js':'text/javascript'})[path.extname(file)]||'application/octet-stream');
   response.end(data);
  });
 });
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const browser=await chromium.launch({headless:true,executablePath:process.env.BLICSA_BROWSER});
 const context=await browser.newContext({viewport:{width:1200,height:800},reducedMotion:'reduce'});
 const results={cases:{},errors:[]};
 try {
  for(const [name,expected] of Object.entries(manifest)){
   const page=await context.newPage(),errors=[];
   page.on('pageerror',error=>errors.push(error.message));
   await page.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
   await page.goto(`http://127.0.0.1:${server.address().port}/${name}/assets/map_template.html`);
   await page.waitForFunction(n=>graph&&sigmaInstance&&graph.order===n,expected.nodes);
   if(await page.locator('#tl-scrub').isVisible())await page.locator('#tl-scrub').press('End');
   await page.locator('#analysis-title').click();
   const method=await page.locator('#analysis-description').innerText();
   const kind=name.split('-').slice(1).join('-');
   if(kind==='legacy'){
    const unknown=await page.evaluate(()=>tr('map_method_unknown'));
    if(method.trim()!==unknown)throw Error(`${name}: invented legacy method`);
   } else if(!method.includes(kind==='terms'?'1/(N−1)':'3')){
    throw Error(`${name}: incomplete method explanation`);
   }
   const node=await page.evaluate(()=>graph.nodes()[0]);
   const point=await page.evaluate(n=>{
    const p=sigmaInstance.graphToViewport(graph.getNodeAttributes(n));
    const box=sigmaInstance.getContainer().getBoundingClientRect();
    return {x:p.x+box.x,y:p.y+box.y};
   },node);
   await page.mouse.click(point.x,point.y);
   await page.waitForTimeout(150);
   await page.locator('#link-select').waitFor({state:'visible'});
   const edges=await page.evaluate(()=>graph.edges(state.selectedNode).map(key=>({key,source:graph.source(key),target:graph.target(key),...graph.getEdgeAttributes(key)})));
   const descriptions=[];
   for(const edge of edges){
    if(kind==='terms'&&![edge.source,edge.target].includes('b'))continue;
    await page.locator('#link-select').selectOption(edge.key);
    const text=await page.locator('#link-description').innerText();
    const expectedNumbers=name.startsWith('en-')?['1.875','1.5']:['1,875','1,5'];
    if(kind==='terms'&&!expectedNumbers.every(number=>text.includes(number)))throw Error(`${name}: formula does not reproduce weight`);
    if(kind==='citation'){
     const identification=await page.evaluate(method=>tr('map_match_'+method),edge.match_method);
     if(!text.includes(identification))throw Error(`${name}: identification method missing`);
     await page.locator('#ui').evaluate(element=>element.scrollTop=element.scrollHeight);
     await page.screenshot({path:path.join(out,name+'-'+edge.match_method+'.png')});
    }
    descriptions.push({edge:edge.key,text});
   }
   if(await page.locator('#link-description img').count()||await page.evaluate(()=>!!window.__injected))throw Error(`${name}: document title executed as HTML`);
   await page.locator('#ui').evaluate(element=>element.scrollTop=element.scrollHeight);
   await page.screenshot({path:path.join(out,name+'-link.png')});
   const overlap=await page.evaluate(()=>{
    const ui=document.getElementById('ui').getBoundingClientRect(),timeline=document.getElementById('timeline');
    return getComputedStyle(timeline).display!=='none'&&ui.bottom>timeline.getBoundingClientRect().top;
   });
   if(overlap)throw Error(`${name}: explanation covers timeline`);
   await page.keyboard.press('Escape');
   if(!(await page.locator('#link-select').isHidden()))throw Error(`${name}: stale link after clearing selection`);
   results.cases[name]={method,descriptions,errors,passed:!errors.length};
   await page.close();
  }
 }catch(error){results.errors.push(error.stack);}
 finally{
  fs.writeFileSync(path.join(out,'results.json'),JSON.stringify(results,null,2));
  await browser.close();server.close();
 }
 if(results.errors.length||Object.values(results.cases).some(c=>!c.passed))process.exitCode=1;
})();
