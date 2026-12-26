"""Offline, end-to-end WebKit smoke test with a temporary database and mock HTTP."""
import json
import tempfile
from pathlib import Path

import AppKit as A
import httpx2
import objc
from PyObjCTools import AppHelper

from tests.test_writelab import MemoryVault, MockTutor
from tests.test_chatgpt import PlanServer
from tests.test_router import FakeRouter
from writelab.plan import ChatGPT
from writelab.demo import example
from writelab.desktop import Desktop, run

FLOW = """
(async()=>{
 const check=(ok,why)=>{if(!ok)throw Error(why);};
 const put=(i,v)=>{const el=$('#paragraph-'+i);el.value=v;el.dispatchEvent(new Event('input'));};
 check(item.exam.chart.kind==='line' && $('.graph'),'initial chart');
 check($('#timer').textContent==='01:00:00' && !item.timer,'one hour ready');
 await dispatch('timer');
 const end=item.timer.deadline;
 check(end>Date.now()+3590000 && end<=Date.now()+3600000,'one hour started');
 await dispatch('settings');await dispatch('template:teacher');
 check($('#template').value.includes('WriteLab IELTS Writing Tutor'),'teacher profile');
 await dispatch('saveTemplate');closeDialog();
 check(item.timer.deadline===end,'clock while settings open');
 const beforeSample=nextId;
 await dispatch('hintToggle');check($$('.idea').length===3,'ideas');
 check(!$('.hint-tabs [data-action="hintTab:phrases"]') && $$('.hint-tabs button').length===2,'no word suggestions');
 check($$('.fields textarea').every(el=>el.autocomplete==='off' && el.getAttribute('writingsuggestions')==='false'),'no autocomplete');
 await dispatch('hintTab:paraphrases');check($$('.phrase').length===2,'paraphrases');
 await dispatch('hintToggle');await dispatch('hintToggle');
 check(nextId===beforeSample && $$('.phrase').length===2,'sample hint toggle must be entirely local');
 $('#hint-question').value='More on comparisons';
 const resultPending=dispatch('askHint');
 await dispatch('task:2');
 await resultPending;
 check(!item.hints['2'].question && item.hints['1'].question==='More on comparisons','no cross-task hints');
 check(item.timer.deadline===end,'no task reset');
 await dispatch('task:1');await dispatch('hintToggle');
 check($('.learner-question').textContent==='More on comparisons','cached hint');
 await dispatch('hintOriginal');check(!$('.learner-question'),'original retained');
 await dispatch('hintToggle');
 await dispatch('switchPlot');check($('table') && $('table').rows.length===7,'data table');
 await dispatch('switchPlot');await dispatch('zoom');check($('.big .graph'),'zoom');closeDialog();
 await dispatch('goal');$('#target').value='7.5';await dispatch('saveGoal');
 check(settings.target===7.5,'goal saved');
 put(0,'Example draft stays here');await dispatch('save');
 await dispatch('timer');await dispatch('submit');
 check(item.timer.snapshot['1'][0]==='Example draft stays here','early submit');
 await dispatch('timer');check($('.submitted-text'),'read submitted answers');closeDialog();
 await dispatch('new');$('#kind').value='line';$('#topic').value='Social';
 await dispatch('generate');
 check(!busy && item.id===2 && item.topic==='Social','generate');
 check(item.hints['1'].target===7.5 && item.hints['2'].target===7.5 && !hintOpen,'prepared before opening');
 const beforeHints=nextId;
 await dispatch('hintToggle');await dispatch('hintToggle');
 await dispatch('task:2');
 await dispatch('hintToggle');check($$('.idea').length===3 && !item.timer,'prepared Task 2');
 await dispatch('hintToggle');
 check(nextId===beforeHints,'no RPC for opening or hiding either panel');
 const paras=PARAS;
 paras.forEach((text,i)=>put(i,text));
 await flush();check(item.timer && !item.timer.submitted,'auto start with typing');
 await dispatch('grade');await dispatch('doGrade');
 check(page==='review' && reviewTab==='notes' && $$('.notes-table tbody tr').length===4,'study notes opened');
 await dispatch('noteGroup:expressions');
 check($$('.note-kind').length===5 && $('.notes-table').textContent.includes('Collocation'),'vocabulary and collocations');
 $('.note-check').click();
 await rpc('history',{query:''});
 check(gradeNow().reviewed.includes('expressions-0') && $('#notes-progress progress').value===1,'reviewed');
 await dispatch('noteGroup:grammar');
 check($$('.note-pattern').length===3 && $('.notes-table').textContent.includes('Building cycle lanes has'),'grammar examples');
 check(notesText().includes('ease congestion')&&notesText().includes('Building cycle lanes have'),'copy study material');
 await dispatch('noteGroup:issues');
 await dispatch('findIssue:1');
 check(document.querySelectorAll('mark').length===4 && $('#issue-1').classList.contains('chosen'), 'grade and anchors');
 check($('#detail-popup')?.textContent.includes('Subject–verb agreement'),'popup via notes');
 $('#anchor-1').scrollIntoView({block:'center'});$('#anchor-1').click();
 check($('#detail-popup .detail-fix strong')?.textContent==='Building cycle lanes has','inline fix popup');
 $('#detail-popup .icon-btn').click();check(!$('#detail-popup'),'dismiss popup');
 check(gradeNow().target===7.5 && $('#attempt').value==='0','attempt and target');
 await dispatch('crit:GR');
 check(document.querySelectorAll('mark').length===1 && $('mark').textContent.includes('have'),'filter');
 await dispatch('try:1');check($('mark').textContent.includes('has'),'apply');
 await dispatch('keep');await dispatch('confirmKeep');
 check(item.answers['2'][1].includes('has many') && item.grades['2'][0].answers[1]===paras[1],'snapshot');
 await dispatch('task:1');put(0,'First test.');await dispatch('grade');await dispatch('doGrade');
 check(item.overall===6 && page==='review','weighted band');
 check($('.review-prompt .graph')&&$('.review-prompt').innerText.includes('percentage of commuters'),'review question');
 await dispatch('switchPlot');check($('.review-prompt table tbody').rows.length===6,'review table');
 await dispatch('zoom');check($('.big table'),'review zoom');
 await dispatch('switchBig');check($('.big .graph'),'review chart switch');closeDialog();
 await dispatch('rtab:tips');check(document.querySelectorAll('.advice').length===4,'tips');
 await dispatch('rtab:rewrite');check(document.querySelectorAll('.reader h4').length===4,'rewrite');
 check($('.takeaways').textContent.includes('for instance'),'teacher expressions');
 check($$('mark.learn').length>=5,'highlight relevant phrases');
 const learn=$('mark.learn');learn.scrollIntoView({block:'center'});learn.click();
 check($('#detail-popup .detail-example')&&$('#detail-popup h3').textContent===learn.textContent,'expression popup');
 hideDetail();
 const select=document.createRange();select.selectNodeContents(learn);
 getSelection().removeAllRanges();getSelection().addRange(select);
 window.shortcut('find');
 check($('#page-find input').value===learn.textContent&&$('#page-find small').textContent.startsWith('1/'),'search selected');
 const look=(value)=>{const input=$('#page-find input');input.value=value;input.dispatchEvent(new Event('input'));};
 look('congestion on routes');check($('#page-find small').textContent==='1/1','search across inline elements');
 check($('.find-rect.current')?.getBoundingClientRect().width>0,'current highlight painted');
 look('   CoNgEsTiOn   ON  ROUTES   ');check($('#page-find small').textContent==='1/1','case and spaces');
 look('BAI VIET CUA BAN');check($('.find-rect.current'),'Vietnamese without accents');
 look('[missing].*');check($('#page-find small').textContent==='0/0','literal search');
 look('transport');window.shortcut('findNext');check($('#page-find small').textContent.startsWith('2/'),'next hit');
 window.shortcut('findPrevious');check($('#page-find small').textContent.startsWith('1/'),'previous hit');
 $('#page-find input').dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
 check(!$('#page-find')&&!$('.find-mirror'),'close search');
 getSelection().removeAllRanges();
 await dispatch('history');$('#search').value='social';await showList();
 check(document.querySelectorAll('.history-item').length===1,'query topic');
 await dispatch('historyTask:2');
 check(historyRows.length===1&&historyRows[0].question===item.exam.task2,'task-specific history');
 await dispatch('versions:0');
 check($('.version-table tbody tr')&&$('[data-action^="gradeVersion:"]'),'versions table');
 const gi=historyRows[0].versions.findIndex(v=>v.grade_id);
 await dispatch('viewVersion:0:'+gi);
 const savedGrade=gradeNow().id;
 await dispatch('regrade');await dispatch('doGrade');
 check(gradeNow().answers[1]===paras[1]&&item.answers['2'][1].includes('has many'),'grade chosen version, keep draft');
 check(item.grades['2'][1].id===savedGrade,'immutable attempts');
 $('#attempt').value='1';$('#attempt').onchange({target:$('#attempt')});await dispatch('noteGroup:expressions');
 check($('.note-check').checked && $('#notes-progress progress').value===1,'notes restored');
 const old=notebook({...gradeNow().result,grammar:undefined,expressions:[{phrase:'ease congestion',meaning:'Giảm ùn tắc'}]});
 check(old.grammar[0].example.includes('has')&&old.expressions[0].example.includes('ease congestion'),'legacy notes');
 await dispatch('history');
 await dispatch('open:1:1');check($('#paragraph-0').value==='Example draft stays here','load old');
 check(item.timer.submitted && item.hints['1'].question==='More on comparisons','persisted timer and hints');
 for(const kind of ['process','map']){
   await dispatch('new');
   const selector=$('#kind');
   check(selector.options.length===6,'five formats and random');
   selector.value=kind;selector.onchange();
   check(!$('#kind-help').hidden&&$('#kind-help').textContent.length>20,'format description');
   await dispatch('generate');
   const graphic=kind==='process'?'.process-flow li':'.site-map';
   const rows=kind==='process'?'.stage-list li':'.map-table tbody tr';
   check(item.exam.chart.kind===kind&&$$(graphic).length===(kind==='process'?8:2),'render '+kind);
   if(kind==='process')check($('.cycle-return')&&$$('.flow-arrow').length===7,'cycle and arrows');
   else check($$('.map-pair figcaption')[1].textContent==='2025','map periods');
   await dispatch('zoom');check($('.big '+graphic),'diagram zoom');
   window.shortcut('find');look(kind==='map'?'primary school':'Melting');
   check($('#page-find small').textContent===(kind==='map'?'1/2':'1/1'),'modal only');
   check($('.find-rect.current')?.getBoundingClientRect().width>0,'highlight inside diagram');
   pageFind.close();
   await dispatch('switchBig');check($$('.big '+rows).length===8,'visual details');closeDialog();
   const calls=nextId;
   await dispatch('hintToggle');check($('.hint-question '+graphic)&&$('.hint-focus'),'hint diagram');
   await dispatch('switchPlot');check($(rows),'data inside hints');
   await dispatch('switchPlot');await dispatch('hintToggle');check(calls===nextId,'local toggle');
   put(0,'My first paragraph.');await dispatch('grade');await dispatch('doGrade');
   check($('.review-prompt '+graphic),'review diagram');
   await dispatch('switchPlot');check($('.review-prompt '+rows),'review diagram details');
   await dispatch('regrade');await dispatch('doGrade');
   check(item.grades['1'].length===2,'diagram regrade');
   await dispatch('history');$('#search').value='';await showList();
   check($(kind==='map'?'.thumbnail .site-map':'.thumbnail .stage-preview'),'history diagram');
   const saved=item.id;
   await dispatch('open:'+saved+':1');check($(graphic)&&item.id===saved,'reopen diagram');
 }
 await dispatch('new');check($('#essay-kind').options.length===8,'task 2 planner');
 $('[data-mode="task2"]').click();$('#topic').value='Transport';$('#essay-kind').value='discussion';
 check($('#task1-format').hidden&&$('#kind').disabled,'no Task 1 settings');
 await dispatch('template:new');await dispatch('backTemplate');
 check($('#task1-format').hidden&&$('#essay-kind').value==='discussion'&&$('#topic').value==='Transport','preserve task 2 choices');
 await dispatch('generate');
 check(!busy&&soloEssay()&&task==='2'&&!$('[data-action="task:1"]'),'standalone Task 2');
 check($('#timer').textContent==='00:40:00'&&$$('.fields textarea').length===4,'solo timer and writing sections');
 await dispatch('hintToggle');check($('.idea')&&!item.timer,'task 2 prepared hints');await dispatch('hintToggle');
 put(0,'The question concerns public transport.');await flush();
 check(item.timer.deadline-Date.now()<=2400000&&timeLeft()>2390,'40 minute deadline');
 await dispatch('timer');check($$('.time-counts span').length===1,'single task submit');await dispatch('submit');
 await dispatch('timer');check(!$('[data-action="submitted:1"]'),'only one saved task');
 await dispatch('gradeSubmitted:2');await dispatch('doGrade');
 check(page==='review'&&gradeNow().answers[0].includes('transport')&&$('.review-prompt .question'),'solo grading');
 await dispatch('write');await dispatch('timer');await dispatch('retake');
 check(soloEssay()&&!item.timer&&task==='2'&&$('#timer').textContent==='00:40:00','solo retake');
 await dispatch('open:1:1');
 await dispatch('settings');await dispatch('provider:chatgpt');
 check(!!$('.openai-login')&&!$('#key'),'login option');
 await dispatch('login');
 check(settings.ready&&settings.provider==='chatgpt'&&$('.welcome-plan'),'welcome');
 await dispatch('welcomeDone');await dispatch('refreshModels');
 check($('#model').options.length===2&&$('#model').value==='gpt-one','catalog');
 $('#model').value='gpt-two';await dispatch('saveSettings');
 check(settings.model==='gpt-two'&&$('.connection-badge').textContent.includes('GPT Two'),'selected ChatGPT model');
 await dispatch('grade');await dispatch('doGrade');
 check(page==='review'&&gradeNow().model==='gpt-two'&&reviewTab==='notes','plan grading');
 await dispatch('settings');await dispatch('askLogout');await dispatch('logout');
 check(!settings.ready&&settings.provider==='chatgpt'&&$('.openai-login'),'sign out without API fallback');
 await dispatch('provider:9router');
 $('#router-location').value='custom';$('#router-location').onchange();
 $('#router-base').value='https://gateway.example.org/ai/v1';$('#router-base').oninput();
 $('#router-key').value='sensitive-test-key';$('#router-persist').checked=false;
 await dispatch('routerModels');
 check($$('#router-results button').length===3,'router model list');
 $('#model').value='gpt-5.4';$('#model').oninput();
 check($$('#router-results button').length===2,'search router models');
 await dispatch('routerPick:0');await dispatch('routerProbe');
 check($('#router-message').className==='success','test router model');
 await dispatch('saveSettings');
 check(settings.provider==='9router'&&settings.ready&&settings.model==='openai/gpt-5.4','router saved');
 check(!JSON.stringify(settings).includes('sensitive-test-key'),'key hidden');
 await dispatch('write');await dispatch('grade');await dispatch('doGrade');
 check(page==='review'&&gradeNow().model==='openai/gpt-5.4'&&reviewTab==='notes','router grading');
 closeDialog();await dispatch('write');
 const oldPractice=item.id;
 await dispatch('intake');
 const setText=(el,value)=>{el.value=value;el.dispatchEvent(new Event('input',{bubbles:true}));};
 const question='Is cycling a better investment than public transport? Discuss both views.';
 setText($('#external-question'),question);setText($('#external-essay'),paras.join('\\n\\n'));
 const area=$('#external-essay');area.focus();area.setSelectionRange(5,11);window.shortcut('find');
 check($('#page-find input').value==='people'&&$('.find-mirror')&&$('#page-find small').textContent.startsWith('1/'),'find selected textarea');
 look('priority to public transport');check($('#page-find small').textContent==='1/1','textarea match');
 check($('.find-mirror span.current')?.textContent==='priority to public transport','visible current match');
 pageFind.close();
 check(area.selectionStart===5&&area.selectionEnd===11,'selection remains');
 area.setSelectionRange(0,0);
 setText(area,('A paragraph of practice text. '.repeat(430))+'LastUniqueWord');
 window.shortcut('find');check(!$('#page-find input').value,'empty search without selection');
 look('LastUniqueWord');
 check(area.scrollTop>0&&$('.find-mirror span.current').getBoundingClientRect().bottom<=area.getBoundingClientRect().bottom+1,'scroll to final match');
 setText(area,"😀 Tôi đã dùng O’Connor.   More text.");
 look("toi da dung o'connor.");check($('.find-mirror span.current')?.textContent==="Tôi đã dùng O’Connor.",'normalised offsets');
 pageFind.close();setText(area,paras.join('\\n\\n'));
 check(splitEssay('one\\n\\ntwo\\n\\nthree\\n\\nfour\\n\\nfive').join(' ').includes('three\\n\\nfour'),'keep additional paragraphs');
 await dispatch('settings');
 $('#language').value='en';await changeAppearance();
 check(document.documentElement.lang==='en'&&$('#dialog-title').textContent==='Settings'&&$('#external-question').value===question,'translate labels only');
 $('#theme').value='dark';await changeAppearance();
 check(document.documentElement.dataset.theme==='dark'&&(await rpc('getSettings')).theme==='dark','persistent dark theme');
 closeDialog();
 await dispatch('practice');await dispatch('intake');
 check($('#external-question').value===question&&$('#external-essay').value===paras.join('\\n\\n'),'intake survives navigation');
 await dispatch('externalGrade');check($('#dialog-title').textContent.includes('Grade Task 2'),'confirm imported');
 await dispatch('doGrade');
 check(page==='review'&&item.source==='external'&&!item.timer&&gradeNow().answers[1]===paras[1],'custom essay review');
 check($('.review-prompt .question').textContent===question&&$('h2').textContent.includes('Results'),'custom prompt');
 const customId=item.id;
 await dispatch('rewrite');await dispatch('startRewrite:copy');
 check(page==='external'&&item.id!==customId&&$('#external-essay').value.includes(paras[1]),'external rewrite');
 await dispatch('history');check(historyTask==='2','external task history');
 $('#search').value='investment';await showList();
 check(historyRows.length===1&&historyRows[0].versions.length===2,'external grouped');
 await dispatch('historyTask:1');check(!historyRows.length,'external absent from Task 1');
 await dispatch('practice');check(item.id===oldPractice,'resume original practice');
 await dispatch('settings');$('#language').value='vi';await changeAppearance();closeDialog();
 put(0,'Last edit before quit');
 window.testState='ok';
})().catch(err=>{window.testState=String(err)+' '+err.stack;});void 0
""".replace("PARAS", json.dumps(example()["grades"]["2"][0]["answers"]))


class TestWindow(Desktop):
    background_test = True
    count = 0
    status = ""

    def applicationDidFinishLaunching_(self, event):
        objc.super(TestWindow,self).applicationDidFinishLaunching_(event)
        self.workspace.vault = MemoryVault()
        self.workspace.store.set_pref("provider", "api")
        self.workspace.tutor_class = MockTutor
        self.plan_server = PlanServer()
        self.workspace.chat = ChatGPT(self.workspace.store.folder, httpx2.MockTransport(self.plan_server.handle))
        self.workspace.router.transport = httpx2.MockTransport(FakeRouter().handle)

    @objc.python_method
    def open_authorization(self, url):
        return self.plan_server.open_browser(url)

    def webView_didFinishNavigation_(self, view, nav):
        self.ready = True
        AppHelper.callLater(.4, self.startTest)

    @objc.python_method
    def startTest(self):
        config = self.web.configuration()
        if hasattr(config, "allowsInlinePredictions"):
            assert not config.allowsInlinePredictions()
        def launched(_, error):
            if error:
                print("Failed to launch test", error, flush=True)
                A.NSApp.stop_(None)
                return
            AppHelper.callLater(.1, self.poll)
        self.web.evaluateJavaScript_completionHandler_(FLOW, launched)

    @objc.python_method
    def poll(self):
        def result(value, error):
            self.count += 1
            if value or error or self.count>120:
                print("Native test:",value,error,flush=True)
                if value == "ok":
                    self.window.performClose_(None)
                else:
                    raise RuntimeError(str(value or error or "timeout"))
            else:
                AppHelper.callLater(.1,self.poll)
        self.web.evaluateJavaScript_completionHandler_("window.testState||''",result)

    def applicationWillTerminate_(self, event):
        saved = self.workspace.store.load(1)["answers"]["1"][0]
        assert saved == "Last edit before quit", saved
        assert self.workspace.store.load(1)["timer"]["snapshot"]["1"][0] == "Example draft stays here"
        print("Quit flush passed.",flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="writelab-check-") as folder:
        run(TestWindow,Path(folder))
