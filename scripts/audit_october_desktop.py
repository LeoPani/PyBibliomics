"""Render the changed desktop controls using synthetic data and temporary storage."""
from pathlib import Path
import sys
import tempfile
import os
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import settings, local_server, project
from scripts.capture_window import captura


def main(destination):
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='blicsa-desktop-audit-') as tmp:
        temporary = Path(tmp)
        settings._OVERRIDE_PATH = temporary/'settings.json'
        class MemoryKeys:
            def get_password(self, *a): return None
            def set_password(self, *a): pass
            def delete_password(self, *a): pass
        settings._keyring = lambda: MemoryKeys()
        project.PROJECTS_DIR = temporary/'projects'
        local_server.DEFAULT_SERVE_DIR = temporary/'serve'
        for name in ('AI_API_KEY', 'GROQ_API_KEY'):
            os.environ[name] = ''
        import main as app_module
        import pandas as pd
        from core.matrix_builders import NetworkGenerator
        from core.visualizer import compute_fa2_layout
        app = app_module.BlicsaApp()
        app.title('Blicsa — auditoria local de outubro')
        app.geometry('1380x880')
        app._dispensa_boas_vindas()
        app._demo_no_browser = True
        errors=[]
        app_module.messagebox.showerror=lambda *a, **kw: errors.append(str(a))
        app_module.messagebox.showinfo=lambda *a, **kw: None
        app_module.messagebox.showwarning=lambda *a, **kw: errors.append(str(a))
        app._switch_tab('import')
        from AppKit import NSApplication
        NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        app.deiconify(); app.lift()
        app.after(1500, app.quit)
        app.mainloop()
        app.focus_force(); app.update()
        for provider in ('openalex', 'crossref', 'pubmed'):
            app._search_provider_var.set(provider)
            app.update()
            captura(destination/f'desktop-filtros-{provider}.png', titulo='auditoria local de outubro')
        # Simulation uses the same MEDLINE dates found by the separate live API probe.
        from core.sources.pubmed import PubMedProvider
        from core.i18n import t
        PubMedProvider.browse = lambda self, *a, **kw: ([self._record_from_medline({
            'TI': 'Exemplo sintético: publicação eletrônica e impressa', 'DP':'2024 Jan',
            'DEP':'20220824', 'AU':'Autor de exemplo', 'LA':'eng', 'PT':'Journal Article'})], 1)
        app._open_browse('Exemplo sintético', 'pubmed', {'year_start':2020,'year_end':2022}, 10)
        app.after(400, app.quit)
        app.mainloop()
        captura(destination/'desktop-pubmed-resultados.png', titulo='auditoria local de outubro')
        app._dataframe = pd.DataFrame({'keywords':[f'termo{i:03}; termo{(i+1)%500:03}' for i in range(500)]})
        old=NetworkGenerator(pd.DataFrame({'keywords':['antes; original']}))
        old.build_keyword_cooccurrence(1)
        app._generator,app._graph = old,old.G
        app._positions=compute_fa2_layout(old.G, iterations=2)
        original_graph=app._graph
        app._min_occ_var.set(1)
        app._field_var.set('keywords')
        app._max_nodes_var.set('500')
        app._max_pct_var.set('')
        app._fa2_iter_var.set(2000)
        app._map_type_var.set(app_module.MAP_TYPES[0])
        app._switch_tab('analises')
        app._tv_analises.set('Mapa')
        app_module._ThreadDaTela(target=app._mapping_worker,args=(None,),daemon=True).start()
        status={'cancel_button_visible':False}
        started=time.monotonic()
        def cancel():
            status['cancel_button_visible']=bool(app._mapping_cancel_btn.winfo_ismapped())
            app._mapping_cancel_btn.invoke()
            captura(destination/'desktop-cancelamento.png', titulo='auditoria local de outubro')
            status['cancel_requested']=app._mapping_cancel.is_set()
            wait()
        def wait():
            if not app._mapping_lock.locked():
                status['previous_map_preserved']=app._graph is original_graph
                status['seconds']=time.monotonic()-started
                status['errors']=errors
                import json
                (destination/'desktop-results.json').write_text(json.dumps(status,indent=2))
                app.destroy()
            elif time.monotonic()-started>45:
                app.destroy()
                raise RuntimeError('Map cancellation timed out')
            else:
                app.after(100,wait)
        def when_visible():
            if app._mapping_cancel_btn.winfo_ismapped():
                cancel()
            elif time.monotonic()-started < 8:
                app.after(20,when_visible)
            else:
                errors.append('Cancel button never visible')
                cancel()
        app.after(20,when_visible)
        app.mainloop()

if __name__=='__main__':main(Path(sys.argv[1]))
