"""Capture the native view with disposable data. Use --showcase for the README gallery."""
import argparse
import tempfile
from pathlib import Path

import AppKit as A
import objc
from WebKit import WKContentWorld
from PyObjCTools import AppHelper

from writelab.desktop import Desktop, run
from writelab.demo import example
from writelab.domain import SAMPLE
from tests.test_writelab import MemoryVault, MockTutor

parser = argparse.ArgumentParser()
parser.add_argument("--showcase", action="store_true")
parser.add_argument("--features", action="store_true")
parser.add_argument("--diagrams", action="store_true")
parser.add_argument("--task2", action="store_true")
options = parser.parse_args()
output = Path(tempfile.mkdtemp(prefix="writelab-ui-"))
print(output, flush=True)
steps = [
    ('write','void 0'),
    ('hints',"""dispatch('timer');dispatch('hintToggle');void 0"""),
    ('paraphrase',"""dispatch('hintTab:paraphrases');void 0"""),
    ('task2',"""document.querySelector('[data-action="task:2"]').click();void 0"""),
    ('history',"""document.querySelector('[data-action="history"]').click();void 0"""),
    ('review',"""document.querySelector('[data-action="demo"]').click();void 0"""),
    ('vocabulary',"""dispatch('noteGroup:expressions');void 0"""),
    ('grammar',"""dispatch('noteGroup:grammar');void 0"""),
    ('compactNotes',"""dispatch('noteGroup:issues');void 0"""),
    ('filter',"""document.querySelector('[data-action="crit:GR"]').click();void 0"""),
    ('settings',"""document.querySelector('[data-action="settings"]').click();void 0"""),
    ('router',"""dispatch('provider:9router');void 0"""),
    ('routerCustom',"""$('#router-location').value='custom';$('#router-location').onchange();void 0"""),
    ('login',"""dispatch('provider:chatgpt');void 0"""),
    ('connected',"""settings.profiles=[{id:'123456',email:'learner@example.com',plan:true,connected:true,
        selected:'gpt-test',models:[{id:'gpt-test',name:'GPT Test'}]}];draftProfile=settings.profile='123456';
        settings.provider='chatgpt';settingsForm();void 0"""),
    ('teacher',"""dispatch('template:teacher');void 0"""),
    ('new',"""closeDialog();newDialog();void 0"""),
    ('small',"""closeDialog();task=item.current='1';renderWrite();void 0"""),
    ('tiny',"""dispatch('hintToggle');void 0"""),
    ('submit',"""dispatch('timer');void 0"""),
]
if options.showcase:
    steps = [
        ("task-1-workspace", "await dispatch('timer')"),
        ("writing-hints", "await dispatch('task:2');await dispatch('hintToggle');await flush()"),
        ("grading-feedback", "await dispatch('demo');await dispatch('rtab:fix');await dispatch('issue:0')"),
        ("study-notes", "await dispatch('rtab:notes');await dispatch('noteGroup:expressions')"),
        ("practice-history", "await dispatch('history')"),
        ("gpt-connections", "await dispatch('settings');await dispatch('provider:9router')"),
    ]


if options.features:
    steps = [
        ("history-cards", "await dispatch('history');await dispatch('historyTask:1')"),
        ("versions", "await dispatch('versions:0')"),
        ("chart-feedback", "closeDialog();await dispatch('result:1:1')"),
        ("band-rewrite", "await dispatch('rtab:rewrite');$('.learn').scrollIntoView({block:'center'});$('.learn').click()"),
        ("correction", "await dispatch('demo');await dispatch('rtab:fix');$('#anchor-1').scrollIntoView({block:'center'});$('#anchor-1').click()"),
        ("find-highlight", """hideDetail();pageFind.open();const find=$('#page-find input');
            find.value='public transport';find.dispatchEvent(new Event('input'));"""),
        ("import-find", """await dispatch('intake');
            const put=(id,v)=>{const area=$(id);area.value=v;area.dispatchEvent(new Event('input'))};
            put('#external-question',item.exam.task2);put('#external-essay',item.grades['1'][0].result.rewrite.join('\\n\\n'));
            pageFind.open();const find=$('#page-find input');find.value='market';find.dispatchEvent(new Event('input'));"""),
        ("display", """await dispatch('settings');$('#language').value='en';await changeAppearance();
            $('#theme').value='dark';await changeAppearance()"""),
        ("import-dark", "closeDialog()"),
        ("dark-compact", "await dispatch('result:1:1')"),
        ("dark-write", "await dispatch('practice')"),
        ("dark-versions", "await dispatch('history');await dispatch('versions:0')"),
        ("dark-review", "closeDialog();await dispatch('demo');await dispatch('rtab:fix')"),
    ]


if options.diagrams:
    steps = [
        ("choose-process", "await dispatch('new');$('#kind').value='process';$('#kind').onchange()"),
        ("process", "await dispatch('generate')"),
        ("process-zoom", "await dispatch('zoom')"),
        ("map", "closeDialog();await dispatch('new');$('#kind').value='map';await dispatch('generate')"),
        ("map-zoom", "await dispatch('zoom')"),
        ("map-data", "await dispatch('switchBig')"),
        ("history-visuals", "closeDialog();await dispatch('history');await dispatch('historyTask:1')"),
        ("compact-map", "await dispatch('open:3:1');document.documentElement.dataset.theme='dark'"),
        ("compact-process", "await dispatch('open:2:1')"),
    ]


if options.task2:
    steps = [
        ("both", "await dispatch('new');$('#kind').value='map';$('#essay-kind').value='discussion';$('#essay-kind').onchange()"),
        ("solo", """$('[data-mode="task2"]').click();$('#topic').value='Urban transport'"""),
        ("solo-writing", "await dispatch('generate')"),
        ("solo-hints", "await dispatch('hintToggle')"),
        ("solo-en", """await dispatch('settings');$('#language').value='en';$('#theme').value='dark';
                    await changeAppearance();closeDialog();await dispatch('new');$('[data-mode="task2"]').click()"""),
    ]


class Preview(Desktop):
    background_test = True
    pos = 0

    def applicationDidFinishLaunching_(self, event):
        objc.super(Preview,self).applicationDidFinishLaunching_(event)
        self.workspace.vault = MemoryVault()
        self.workspace.store.set_pref("provider", "api")
        self.workspace.tutor_class = MockTutor
        if options.diagrams or options.task2:
            self.window.setContentSize_((1280, 940))
        if options.showcase or options.features:
            self.window.setContentSize_((1280, 940))
            self.workspace.store.set_pref("provider", "chatgpt")
            store = self.workspace.store
            item = store.load()
            item["answers"]["1"][:2] = [
                "The graph shows how the share of commuters cycling to work changed in three European cities between 2000 and 2020.",
                "Overall, all three cities ended the period above their starting figures. Amsterdam led throughout, while Berlin consistently recorded the lowest share.",
            ]
            store.save(item["id"], item["revision"], item["answers"], item["elapsed"], "1")
            essay = store.create(SAMPLE.model_copy(update={"title": "Cycling or public transport?"}), "sample", "")
            grade = example()["grades"]["2"][0]
            essay["answers"]["2"] = grade["answers"]
            store.save(essay["id"], essay["revision"], essay["answers"], essay["elapsed"], "2")
            store.add_grade(essay["id"], "2", grade["answers"], grade["result"], grade["target"], grade["model"])
            if options.showcase:
                for title, kind, question in (
                    ("Funding for the Arts", "Opinion", "Some people believe that governments should spend less on the arts and more on public services. To what extent do you agree or disagree?"),
                    ("Flexible Working Hours", "Advantages and disadvantages", "Many employers now allow people to choose their working hours. Do the advantages of this development outweigh the disadvantages?"),
                ):
                    store.create(SAMPLE.model_copy(update={"title": title, "essay_type": kind, "task2": question}),
                                 "example", "")
            if options.features:
                for elapsed in (934,1125):
                    store.add_grade(item["id"], "1", item["answers"]["1"], grade["result"], grade["target"], grade["model"], elapsed)
            store.set_pref("active", item["id"])

    def webView_didFinishNavigation_(self, view, nav):
        self.ready = True
        AppHelper.callLater(.55, self.step)

    @objc.python_method
    def step(self):
        if self.pos == len(steps):
            self.window.orderOut_(None)
            A.NSApp.stop_(None)
            AppHelper.stopEventLoop()
            return
        name, js = steps[self.pos]
        if name in ('compactNotes','dark-compact'):
            self.window.setContentSize_((865,675))
        if name == 'small':
            self.window.setContentSize_((1130,730))
        if name in ('tiny', 'compact-map'):
            self.window.setContentSize_((875,655))
        def completed(_,err):
            if err:
                print('JS ERROR',err, flush=True)
            # Allow the transient creation toast to fade before capturing the diagrams.
            delay = 3.2 if name in ("process", "map", "solo-writing") else .32
            AppHelper.callLater(delay, self.snapshot)
        if options.showcase or options.features or options.diagrams or options.task2:
            self.web.callAsyncJavaScript_arguments_inFrame_inContentWorld_completionHandler_(
                js, {}, None, WKContentWorld.pageWorld(), completed)
        else:
            self.web.evaluateJavaScript_completionHandler_(js, completed)

    @objc.python_method
    def snapshot(self):
        name = steps[self.pos][0]
        def info(v,err):
            print(name,v,err,flush=True)
        self.web.evaluateJavaScript_completionHandler_(
            """JSON.stringify([document.body.innerText.slice(0,80),...['.prompt-body','.fields','.editor-bottom'].map(s=>{let n=document.querySelector(s);return n?[n.clientHeight,n.scrollHeight,n.clientWidth,n.scrollWidth]:null;})])""",info)
        def complete(img,err):
            if not err:
                data=A.NSBitmapImageRep.imageRepWithData_(img.TIFFRepresentation())
                data.representationUsingType_properties_(A.NSBitmapImageFileTypePNG,{}).writeToFile_atomically_(str(output/(name+'.png')),True)
            else:
                print(err,flush=True)
            self.pos+=1
            AppHelper.callLater(.05,self.step)
        self.web.takeSnapshotWithConfiguration_completionHandler_(None,complete)


if __name__ == '__main__':
    run(Preview,output/'db')
