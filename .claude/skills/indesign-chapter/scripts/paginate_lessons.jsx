// paginate_lessons.jsx  Lessons start on right-hand pages (NEXT_ODD_PAGE on the page-break blank), opener/blank pages use master [None],
// body pages A-Master, spare empty pages at the end removed. Works on the open working copy. ES3/CS6.
try{
var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();var st=null,mx=0,i,k;
for(i=0;i<doc.stories.length;i++){if(doc.stories[i].paragraphs.length>mx){mx=doc.stories[i].paragraphs.length;st=doc.stories[i];}}
doc.textPreferences.smartTextReflow=false;
var stage=arguments[0]||'breaks';var log=[],n=st.paragraphs.length,set=0;
if(stage==='breaks')for(i=1;i<n;i++){var p=st.paragraphs[i];if(/^Lesson Plan\s+\d+/.test(p.contents)){var b=st.paragraphs[i-1];if(b.contents.replace(/[\s\u00A0]/g,'')===''){b.startParagraph=StartParagraph.NEXT_ODD_PAGE;set++;}else log.push('WARN no blank before '+p.contents.substr(0,15));}}
log.push('odd-page breaks set: '+set);
// add pages while overset
var guard=0;
while(stage==='pages'&&st.overflows&&guard<60){var lastF=st.textContainers[st.textContainers.length-1];var lp=lastF.parentPage;
 var np=doc.pages.add(LocationOptions.AT_END);try{np.appliedMaster=doc.masterSpreads.itemByName('A-Master');}catch(e){}
 var nf=lastF.duplicate(np);try{lastF.nextTextFrame=nf;}catch(e){log.push('thread err '+e.message);break;}
 guard++;}
log.push('pages added: '+guard+' overflows='+st.overflows);
// masters
var openers=0,blanks=0,body=0;
for(i=2;stage==='masters'&&i<doc.pages.length;i++){var pg=doc.pages[i];var tfs=pg.textFrames;var txt='',has=false;
 for(k=0;k<tfs.length;k++){if(tfs[k].parentStory.id===st.id){has=true;txt+=tfs[k].contents;}}
 if(!has)continue;
 var clean=txt.replace(/[\s\u00A0]/g,'');
 var isOpen=/^Lesson Plan\s*\d+/.test(txt.replace(/^[\s\u00A0]+/,''));
 try{
 if(isOpen){if(pg.appliedMaster!==null){pg.appliedMaster=NothingEnum.NOTHING;}openers++;}
 else if(clean===''){if(pg.appliedMaster!==null){pg.appliedMaster=NothingEnum.NOTHING;}blanks++;}
 else{var am=doc.masterSpreads.itemByName('A-Master');if(pg.appliedMaster===null||pg.appliedMaster.name!=='A-Master'){pg.appliedMaster=am;}body++;}
 }catch(e){log.push('master err page '+pg.name+': '+e.message);}}
if(stage==='masters')log.push('openers='+openers+' blank pages='+blanks+' body='+body);
// remove trailing empty pages
var rem=0;
while(stage==='trim'&&doc.pages.length>3){var lpg=doc.pages[doc.pages.length-1];var t2='';for(k=0;k<lpg.textFrames.length;k++)t2+=lpg.textFrames[k].contents;
 if(lpg.allPageItems.length>0&&t2.replace(/[\s\u00A0]/g,'')!==''){break;}
 // only remove if it holds nothing but empty story frames
 var onlyStory=true;for(k=0;k<lpg.allPageItems.length;k++){var it=lpg.allPageItems[k];if(!(it.constructor.name==='TextFrame'&&it.parentStory.id===st.id)){onlyStory=false;}}
 if(!onlyStory)break;
 lpg.remove();rem++;}
log.push(stage+': trailing empty pages removed: '+rem+' total pages='+doc.pages.length+' overflows='+st.overflows);
doc.save();
log.join('\n')
}catch(e){'ERROR line '+e.line+': '+e.message}
