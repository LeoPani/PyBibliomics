"""Identical workload runner for clean baseline and corrected checkout."""
import sys,json,time,tracemalloc,gc,platform,hashlib
from pathlib import Path
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
from scripts.benchmark_maps import corpus_sintetico
from core.matrix_builders import NetworkGenerator
from core.term_extraction import extract_terms
from core.visualizer import compute_fa2_layout
from core.sigma_exporter import build_sigma_payload
results={'python':sys.version.split()[0],'system':platform.platform(),'hash_seed':0,'repetitions':3,'layout_iterations':100,'rows':[]}
for size in (1000,5000):
 df=corpus_sintetico(size)
 corpus_hash=hashlib.sha256(df.to_json(orient='records').encode()).hexdigest()
 for repeat in range(3):
  gc.collect();tracemalloc.start();start=time.perf_counter()
  r={'docs':size,'repeat':repeat+1,'corpus_sha256':corpus_hash}
  t=time.perf_counter();extract_terms(df,fields='both',min_occurrences=5 if size==1000 else 15);r['extraction_s']=time.perf_counter()-t
  t=time.perf_counter();g=NetworkGenerator(df).build_keyword_cooccurrence(5 if size==1000 else 15);r['network_s']=time.perf_counter()-t
  r['nodes'],r['edges']=len(g),g.number_of_edges()
  graph_data={'nodes':sorted(g.nodes()),'edges':sorted((min(u,v),max(u,v),d['weight']) for u,v,d in g.edges(data=True))}
  r['network_sha256']=hashlib.sha256(json.dumps(graph_data,sort_keys=True).encode()).hexdigest()
  t=time.perf_counter();pos=compute_fa2_layout(g,iterations=100);r['layout_s']=time.perf_counter()-t
  t=time.perf_counter();build_sigma_payload(g,pos,max_edges=2000);r['payload_s']=time.perf_counter()-t
  r['total_s']=time.perf_counter()-start;r['peak_mb']=tracemalloc.get_traced_memory()[1]/1024**2;tracemalloc.stop()
  results['rows'].append(r)
  print(json.dumps(r),flush=True)
Path(sys.argv[2]).write_text(json.dumps(results,indent=2))
