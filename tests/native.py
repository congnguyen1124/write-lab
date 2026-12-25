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
 check(gradeNow().target===7.5 && $('#attempt').value==='0','attempt and target');
 await dispatch('crit:GR');
 check(document.querySelectorAll('mark').length===1 && $('mark').textContent.includes('have'),'filter');
 await dispatch('try:1');check($('mark').textContent.includes('has'),'apply');
 await dispatch('keep');await dispatch('confirmKeep');
 check(item.answers['2'][1].includes('has many') && item.grades['2'][0].answers[1]===paras[1],'snapshot');
 await dispatch('task:1');put(0,'First test.');await dispatch('grade');await dispatch('doGrade');
 check(item.overall===6 && page==='review','weighted band');
 await dispatch('rtab:tips');check(document.querySelectorAll('.advice').length===4,'tips');
 await dispatch('rtab:rewrite');check(document.querySelectorAll('.reader h4').length===4,'rewrite');
 check($('.takeaways').textContent.includes('for instance'),'teacher expressions');
 await dispatch('history');$('#search').value='social';await showList();
 check(document.querySelectorAll('.history-item').length===1,'query topic');
 await dispatch('result:2:2');await dispatch('noteGroup:expressions');
 check($('.note-check').checked && $('#notes-progress progress').value===1,'notes restored');
 const old=notebook({...gradeNow().result,grammar:undefined,expressions:[{phrase:'ease congestion',meaning:'Giảm ùn tắc'}]});
 check(old.grammar[0].example.includes('has')&&old.expressions[0].example.includes('ease congestion'),'legacy notes');
 await dispatch('history');
 await dispatch('open:1:1');check($('#paragraph-0').value==='Example draft stays here','load old');
 check(item.timer.submitted && item.hints['1'].question==='More on comparisons','persisted timer and hints');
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
