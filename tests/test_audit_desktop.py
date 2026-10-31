"""Desktop regressions for October; synthetic data and isolated configuration."""
import threading

import networkx as nx
import pandas as pd


def test_cancel_button_preserves_previous_map_during_layout(monkeypatch):
    import main
    app = main.BlicsaApp()
    app._dispensa_boas_vindas()
    app._demo_no_browser = True
    app._dataframe = pd.DataFrame({'keywords':['a; b', 'a; c'], 'year':[2020,2022]})
    previous = nx.path_graph(['previous-a', 'previous-b'])
    app._graph = previous
    app._positions = {'previous-a':(0,0), 'previous-b':(1,1)}
    app._min_occ_var.set(1)
    app._max_nodes_var.set('100')
    app._max_pct_var.set('')
    app._map_type_var.set(main.MAP_TYPES[0])
    started=threading.Event()
    failures=[]
    published=[]
    monkeypatch.setattr(app, '_publish_sigma_map', lambda: published.append(True))
    monkeypatch.setattr(main.messagebox,'showerror',lambda *a, **kw: failures.append(a))
    def layout(graph, *, cancel_event, **kwargs):
        started.set()
        if not cancel_event.wait(5):
            raise RuntimeError('The cancel button did not reach the worker')
        raise InterruptedError('cancelled')
    monkeypatch.setattr(main,'compute_fa2_layout',layout)
    worker=main._ThreadDaTela(target=app._mapping_worker,args=(None,),daemon=True)
    seen={'pressed':False}
    def poll():
        if started.is_set() and not seen['pressed']:
            seen['pressed']=True
            app._mapping_cancel_btn.invoke()
        if seen['pressed'] and not app._mapping_lock.locked():
            app.quit()
        else:
            app.after(10,poll)
    app.after(10,poll)
    app.after(8000,app.quit)
    worker.start()
    app.mainloop()
    try:
        assert seen['pressed'] and app._mapping_cancel.is_set()
        assert app._graph is previous
        assert app._positions == {'previous-a':(0,0), 'previous-b':(1,1)}
        assert not published and not failures
        assert not app._mapping_lock.locked()
    finally:
        app.destroy()


def test_pubmed_date_scope_and_online_year_are_visible_in_results():
    import customtkinter as ctk
    from core.browse import Page
    from core.i18n import t
    from core.sources.pubmed import PubMedProvider
    from ui.search_feed import SearchFeedView
    root=ctk.CTk()
    root.geometry('1200x800')
    view=SearchFeedView(root,lambda *a:None,lambda:None)
    view.pack(fill='both',expand=True)
    record=PubMedProvider(api_key='')._record_from_medline({
        'TI':'Synthetic publication', 'DP':'2024 Jan','DEP':'20220824','LA':'eng'})
    view.set_filter_scope(t('search.scope.pubmed'))
    view.load_browse_page(Page(records=[record],total=1))
    root.deiconify();root.update_idletasks()
    try:
        assert view.scope_lbl.cget('text') == t('search.scope.pubmed')
        assert view.scope_lbl.winfo_manager() == 'pack'
        assert view._header.cget('height') >= 100
        pending=[view];texts=[]
        while pending:
            widget=pending.pop()
            if isinstance(widget,ctk.CTkLabel):texts.append(str(widget.cget('text')))
            pending.extend(widget.winfo_children())
        assert '2024' in texts
        assert t('search.online_year',year=2022) in texts
        assert view.records[0]['year'] == 2024
        assert view.records[0]['year_online'] == 2022
    finally:
        root.destroy()


def test_completed_layout_cannot_replace_a_project_opened_during_calculation(monkeypatch, tmp_path):
    import main
    from core import project
    monkeypatch.setattr(project, 'PROJECTS_DIR', tmp_path)
    destination = project.create_project('New project')
    app = main.BlicsaApp()
    app._dispensa_boas_vindas()
    app._dataframe = pd.DataFrame({'keywords': ['a; b', 'a; c']})
    app._min_occ_var.set(1)
    app._max_nodes_var.set('100')
    app._max_pct_var.set('')
    app._map_type_var.set(main.MAP_TYPES[0])
    publications, failures = [], []
    monkeypatch.setattr(app, '_publish_sigma_map', lambda: publications.append(True))
    monkeypatch.setattr(main.messagebox, 'showerror', lambda *a, **kw: failures.append(a))
    # Synchronous deterministic boundary: the project changes exactly while the
    # worker is waiting for layout, as can happen during a slow native FA2 call.
    def layout(graph, **kwargs):
        app._set_active_project(destination)
        return {n: (i, 0) for i, n in enumerate(graph)}
    monkeypatch.setattr(main, 'compute_fa2_layout', layout)
    try:
        app._mapping_worker_impl(None)
        app.update()
        assert app._active_project == destination
        assert app._dataframe is None and app._graph is None
        assert app._positions == {}
        assert not publications and not failures
        assert project.load_backlog(destination) == []
    finally:
        app.destroy()


def test_gallery_save_from_old_tab_updates_its_original_project_and_card(monkeypatch, tmp_path):
    import customtkinter as ctk
    import main
    from core import project
    from core.sigma_exporter import build_sigma_payload
    monkeypatch.setattr(main, 'REPORTS_DIR', tmp_path / 'reports')
    first = project.create_project('First synthetic project')
    second = project.create_project('Second synthetic project')
    app = main.BlicsaApp()
    app._dispensa_boas_vindas()
    graph = nx.Graph()
    graph.add_edge('a', 'b', weight=1.5)
    graph.graph['analysis'] = {'kind': 'terms', 'counting': 'fractional'}
    try:
        app._set_active_project(first)
        published = app._register_gallery_map(build_sigma_payload(graph, {'a': (0, 0), 'b': (1, 1)}))
        app._set_active_project(second)
        capability = published['meta']['gallery']
        saved = app._map_gallery.save(capability['map_id'], capability['token'], 'Chosen synthetic map', {}, 'old-tab')
        app._consume_gallery_saves()
        first_log = project.load_backlog(first)
        assert len(first_log) == 1 and first_log[0]['action'] == 'map'
        assert project.load_backlog(second) == []
        exported = project.project_dir(first) / first_log[0]['detail']['caminho_relativo']
        assert exported.read_bytes() == saved.path.read_bytes()
        assert saved.path.parent == main.REPORTS_DIR
        assert graph['a']['b']['weight'] == 1.5
        pending, texts = [app._gallery_scroll], []
        while pending:
            widget = pending.pop()
            if isinstance(widget, ctk.CTkLabel):
                texts.append(widget.cget('text'))
            pending.extend(widget.winfo_children())
        assert 'Chosen synthetic map' in texts
        # A retry and a second queue poll cannot append duplicate history.
        app._map_gallery.save(capability['map_id'], capability['token'], 'Chosen synthetic map', {}, 'old-tab')
        app._consume_gallery_saves()
        assert len(project.load_backlog(first)) == 1
    finally:
        app.destroy()


def test_desktop_save_button_saves_loaded_map_without_recalculation(monkeypatch, tmp_path):
    import main
    monkeypatch.setattr(main, 'REPORTS_DIR', tmp_path / 'reports')
    app = main.BlicsaApp()
    app._dispensa_boas_vindas()
    graph = nx.DiGraph()
    graph.add_edge('a', 'b', weight=1.5)
    app._graph = graph
    app._positions = {'a': (0, 0), 'b': (1, 1)}
    messages, failures = [], []
    monkeypatch.setattr(main.messagebox, 'showinfo', lambda *args: messages.append(args))
    monkeypatch.setattr(main.messagebox, 'showerror', lambda *args: failures.append(args))
    monkeypatch.setattr(app, '_mapping_worker', lambda *args: failures.append('Recalculation'))
    try:
        app._save_map_to_gallery()
        assert messages and not failures
        assert len(list(main.REPORTS_DIR.glob('*.html'))) == 1
        assert graph.is_directed() and graph['a']['b']['weight'] == 1.5
    finally:
        app.destroy()
