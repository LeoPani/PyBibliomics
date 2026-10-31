const fs=require('node:fs'),http=require('node:http'),path=require('node:path');
const {chromium}=require('playwright');
(async()=>{
 const root=path.resolve(process.argv[2]),out=path.resolve(process.argv[3]);fs.mkdirSync(out,{recursive:true});
 const server=http.createServer((req,res)=>{res.setHeader('Content-Type','text/html');res.end(fs.readFileSync(path.join(root,'map.html')));});
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const browser=await chromium.launch({headless:true,executablePath:process.env.BLICSA_BROWSER});
 const page=await browser.newPage({viewport:{width:1200,height:900}}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
 try{
  await page.goto(`http://127.0.0.1:${server.address().port}/map.html`);
  await page.waitForFunction(()=>window.network&&network.body.data.edges.length===3);
  await page.evaluate(()=>{network.stopSimulation();network.fit({animation:false});});
  await page.waitForTimeout(250);
  const result=await page.evaluate(()=>({nodes:network.body.data.nodes.length,edges:network.body.data.edges.get().map(e=>({from:e.from,to:e.to,arrows:e.arrows}))}));
  if(result.nodes!==3||result.edges.length!==3||result.edges.some(e=>e.arrows!=='to'))throw Error('Reciprocal directed links were lost');
  await page.screenshot({path:path.join(out,'secondary-directed.png')});
  fs.writeFileSync(path.join(out,'results.json'),JSON.stringify({result,errors,passed:!errors.length},null,2));
 }finally{await browser.close();server.close();}
 if(errors.length)process.exitCode=1;
})();
