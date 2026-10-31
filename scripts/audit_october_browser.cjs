/* Run with Node + Playwright. Real local Sigma, DOM interactions and PNG downloads. */
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const { chromium } = require('playwright');

(async () => {
 const root=path.resolve(process.argv[2]), out=path.resolve(process.argv[3]);
 fs.mkdirSync(out,{recursive:true});
 const manifest=JSON.parse(fs.readFileSync(path.join(root,'manifest.json')));
 const server=http.createServer((req,res)=>{
  const file=path.resolve(root,'.'+decodeURIComponent(new URL(req.url,'http://localhost').pathname));
  if(!file.startsWith(root+path.sep)){res.writeHead(403).end();return;}
  fs.readFile(file,(err,data)=>{
   if(err){res.writeHead(404).end();return;}
   const type={'.js':'text/javascript','.json':'application/json','.html':'text/html','.svg':'image/svg+xml'}[path.extname(file)]||'application/octet-stream';
   res.setHeader('Content-Type',type);res.setHeader('Cache-Control','no-store');res.end(data);
  });
 });
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const browser=await chromium.launch({headless:true, executablePath:process.env.BLICSA_BROWSER});
 const context=await browser.newContext({viewport:{width:1200,height:800},reducedMotion:'reduce',acceptDownloads:true});
 const results={browser:browser.version(),headless:true,viewport:'1200x800',cases:{},errors:[]};
 try {
 for(const [name,expected] of Object.entries(manifest)) {
  if(process.env.BLICSA_CASES && !process.env.BLICSA_CASES.split(',').includes(name))continue;
  const page=await context.newPage(); const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
  const start=Date.now();
  await page.goto(`http://127.0.0.1:${server.address().port}/${name}/assets/map_template.html`);
  if(expected.expected_error) {
   await page.waitForTimeout(150);
   await page.screenshot({path:path.join(out,name+'-error.png')});
   await page.locator('#map-error').waitFor({timeout:2000});
   const message=await page.locator('#map-error').innerText();
   fs.copyFileSync(path.join(root,'termos/assets/graph.json'),path.join(root,name,'assets/graph.json'));
   await page.locator('#map-retry').click();
   await page.waitForFunction(n=>typeof graph!=='undefined'&&graph&&sigmaInstance&&graph.order===n,expected.recovery_nodes);
   await page.waitForTimeout(250);
   await page.screenshot({path:path.join(out,name+'-recovered.png')});
   results.cases[name]={expected_error:true,message,recovered:true,errors};
   await page.close();continue;
  }
  if(expected.nodes===0) {
   await page.locator('#empty-msg').waitFor();
   await page.screenshot({path:path.join(out,name+'.png')});
   results.cases[name]={emptyMessage:await page.locator('#empty-msg').innerText(),errors};
   await page.close();continue;
  }
  await page.waitForFunction(n=>graph && sigmaInstance && graph.order===n,expected.nodes);
  await page.waitForTimeout(300);
  const framing=await page.evaluate(()=>{
   const box=sigmaInstance.getContainer().getBoundingClientRect(), ui=document.getElementById('ui').getBoundingClientRect();
   return graph.mapNodes((n,a)=>{const p=sigmaInstance.graphToViewport(a);return {node:n,inCanvas:p.x>=0&&p.x<=box.width&&p.y>=0&&p.y<=box.height,underPanel:p.x+box.x>=ui.left&&p.x+box.x<=ui.right&&p.y+box.y>=ui.top&&p.y+box.y<=ui.bottom};});
  });
  const r={framing,load_ms:Date.now()-start,expected,actual:await page.evaluate(()=>({nodes:graph.order,edges:graph.size,labels:graph.mapNodes((n,a)=>a.label),edge_weights:graph.mapEdges((e,a,s,t)=>[s,t,a.weight]).sort()})),modes:{},errors};
  r.densityTimeline=await page.evaluate(()=>{
   const last=timeline.index; timeline.index=0; const early=computeDensityGrid(16,16,.1);
   const earlyVisible=window.BlicsaMap.visibleNodeCount(); timeline.index=last; const late=computeDensityGrid(16,16,.1);
   return {earlyVisible,total:graph.order,changed:Array.from(early.grid).some((v,i)=>v!==late.grid[i])};
  });
  await page.locator('#size-by').selectOption('strength');
  r.strengthSizes=await page.evaluate(()=>({strengths:graph.mapNodes((n,a)=>a.strength),sizes:graph.mapNodes(n=>window.BlicsaMap.debugNode(n).computed.size)}));
  await page.screenshot({path:path.join(out,`${name}-strength.png`)});
  await page.locator('#size-by').selectOption('occurrences');
  for(const mode of ['network','overlay','density']) {
   await page.locator('#tab-'+mode).click();
   await page.waitForTimeout(250);
   const active=await page.evaluate(()=>state.mode);
   if(active!==mode) throw Error(`${name}: mode did not change`);
   await page.screenshot({path:path.join(out,`${name}-${mode}.png`)});
   if(mode==='network')r.edgeSegments=await page.evaluate(()=>{
    const box=sigmaInstance.getContainer().getBoundingClientRect();
    return graph.mapEdges((e,a,s,t)=>({
     key:e,hidden:!!sigmaInstance.getEdgeDisplayData(e).hidden,
     source:sigmaInstance.graphToViewport(graph.getNodeAttributes(s)),
     target:sigmaInstance.graphToViewport(graph.getNodeAttributes(t)),
     offset:{x:box.x,y:box.y}}));
   });
   const downloadPromise=page.waitForEvent('download');
   await page.locator('#export-btn').click();
   const dl=await downloadPromise;
   await dl.saveAs(path.join(out,`${name}-${mode}-export.png`));
   const densityBehindGraph=await page.evaluate(()=>{
     const density=Number(getComputedStyle(densityCanvas).zIndex)||0;
     return [...sigmaInstance.getContainer().querySelectorAll('canvas')].filter(c=>c!==densityCanvas)
       .every(c=>(Number(getComputedStyle(c).zIndex)||0)>density);
   });
   const controlsOverlap=await page.evaluate(()=>{
     const l=document.getElementById('legend'),t=document.getElementById('timeline');
     if(getComputedStyle(l).display==='none'||getComputedStyle(t).display==='none')return false;
     const a=l.getBoundingClientRect(),b=t.getBoundingClientRect();
     return a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top;
   });
   r.modes[mode]={active,export:dl.suggestedFilename(),controlsOverlap,densityBehindGraph};
  }
  await page.locator('#tab-network').click();
  const containerBox=await page.locator('#container').boundingBox();
  const before=await page.evaluate(()=>sigmaInstance.getCamera().getState());
  await page.mouse.move(containerBox.x+containerBox.width/2,containerBox.y+containerBox.height/2);await page.mouse.wheel(0,-200);
  await page.waitForTimeout(300);
  const after=await page.evaluate(()=>sigmaInstance.getCamera().getState());
  r.zoomWorked=after.ratio<before.ratio;
  await page.locator('#reset-btn').click();
  if(await page.locator('.cluster-item').count()) {
   await page.locator('.cluster-item').first().click();
   r.hiddenClusters=await page.evaluate(()=>state.hiddenClusters.size);
   await page.locator('.cluster-item').first().click();
  }
  const target=await page.evaluate(()=>graph.nodes()[0]);
  await page.locator('#search').fill(target);
  await page.waitForTimeout(300);
  r.search=await page.evaluate(()=>{const a=graph.getNodeAttributes(state.selectedNode);return {selected:state.selectedNode,viewport:sigmaInstance.graphToViewport(a),camera:sigmaInstance.getCamera().getState()};});
  r.searchInView=r.search.viewport.x>=0&&r.search.viewport.x<=containerBox.width&&r.search.viewport.y>=0&&r.search.viewport.y<=containerBox.height;
  await page.screenshot({path:path.join(out,`${name}-search.png`)});
  await page.keyboard.press('Escape');await page.locator('#reset-btn').click();
  const pick=await page.evaluate(()=>graph.mapNodes((n,a)=>({n,...sigmaInstance.graphToViewport(a)})).find(p=>p.x>50&&p.x<sigmaInstance.getContainer().offsetWidth-50&&p.y>50&&p.y<sigmaInstance.getContainer().offsetHeight-50));
  if(pick){await page.mouse.click(pick.x+containerBox.x,pick.y+containerBox.y);r.clickSelected=await page.evaluate(()=>state.selectedNode);r.clickExpected=pick.n;}
  if(name==='500_nos') {
   r.animation=await page.evaluate(()=>new Promise(resolve=>{
    const intervals=[];let previous=performance.now(),start=previous;
    function frame(now){intervals.push(now-previous);previous=now;
     sigmaInstance.getCamera().setState({angle:(now-start)/8000});
     if(now-start<3000)requestAnimationFrame(frame);else{intervals.sort((a,b)=>a-b);resolve({frames:intervals.length,duration_ms:now-start,fps:intervals.length*1000/(now-start),p95_ms:intervals[Math.floor(intervals.length*.95)]});}}
    requestAnimationFrame(frame);
   }));
   r.webgl=await page.evaluate(()=>{const gl=document.createElement('canvas').getContext('webgl');if(!gl)return null;const ext=gl.getExtension('WEBGL_debug_renderer_info');return ext?{vendor:gl.getParameter(ext.UNMASKED_VENDOR_WEBGL),renderer:gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)}:{vendor:gl.getParameter(gl.VENDOR)};});
  }
  r.contractPassed = r.framing.every(p=>p.inCanvas&&!p.underPanel) && Object.values(r.modes).every(m=>!m.controlsOverlap&&m.densityBehindGraph) && r.actual.nodes===expected.nodes && r.actual.edges===expected.edges &&
    (!expected.edge_weights || JSON.stringify(r.actual.edge_weights)===JSON.stringify(expected.edge_weights.slice().sort())) &&
    JSON.stringify(r.actual.labels.slice().sort())===JSON.stringify(expected.labels.slice().sort()) &&
    r.searchInView && r.zoomWorked && r.clickSelected===r.clickExpected &&
    (new Set(r.strengthSizes.strengths).size===1 || new Set(r.strengthSizes.sizes).size>1) &&
    (r.densityTimeline.earlyVisible===r.densityTimeline.total || r.densityTimeline.changed);
  if(!r.contractPassed)results.errors.push(name+': interaction or data contract failed');
  results.cases[name]=r;
  if(name==='coautoria'||name==='citacao_direta') {
    await page.setViewportSize({width:1600,height:1200});
    await page.goto(`http://127.0.0.1:${server.address().port}/${name}/assets/map.svg`);
    await page.screenshot({path:path.join(out,`${name}-svg.png`)});
  }
  await page.close();
 }
 } catch(e){results.errors.push(e.stack);}
 finally {fs.writeFileSync(path.join(out,'browser-results.json'),JSON.stringify(results,null,2));await browser.close();server.close();}
 if(results.errors.length||Object.values(results.cases).some(c=>c.errors?.length))process.exitCode=1;
})();
