"""Visible Tk scroll timing; event intervals are not a display FPS measurement."""
import sys,time,json,statistics,tracemalloc
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import customtkinter as ctk
from ui.search_feed import SearchFeedView
results=[]
for repeat in range(3):
 root=ctk.CTk();root.title('Blicsa — medição sintética de rolagem');root.geometry('1200x800')
 view=SearchFeedView(root,lambda *a:None,lambda:None)
 view.pack(fill='both',expand=True);root.update()
 records=[dict(title=f'Estudo sintético {i}',year=2020+i%5,authors='Autor A; Autor B',source='Revista de exemplo',citations=i%40,abstract='Resumo sintético para medir rolagem.',doi=f'10.test/{i}',language='en') for i in range(5000)]
 tracemalloc.start();start=time.perf_counter();view.load_results(records,'5.000 registros sintéticos');root.update_idletasks()
 load=time.perf_counter()-start;intervals=[];costs=[];last=time.perf_counter()
 def step():
  global last
  now=time.perf_counter();intervals.append((now-last)*1000);last=now
  t=time.perf_counter();view.feed._parent_canvas.yview_scroll(2 if (len(intervals)//30)%2==0 else -2,'units');root.update_idletasks();costs.append((time.perf_counter()-t)*1000)
  if len(intervals)<120:root.after(16,step)
  else:root.quit()
 root.after(16,step);root.mainloop()
 rows={'repeat':repeat+1,'records':len(view.records),'cards':len(view.cards),'load_s':load,'scroll_actions':len(costs),'action_p95_ms':sorted(costs)[int(len(costs)*.95)],'event_interval_p95_ms':sorted(intervals)[int(len(intervals)*.95)],'peak_mb':tracemalloc.get_traced_memory()[1]/1024**2}
 tracemalloc.stop();results.append(rows);print(json.dumps(rows),flush=True);root.destroy()
Path(sys.argv[2]).write_text(json.dumps({'measurement':'Tk event intervals and action costs; not presented FPS','rows':results},indent=2))
