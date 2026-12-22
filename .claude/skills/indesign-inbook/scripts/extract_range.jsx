// extract_range.jsx args:[cfg, fromChapter, outBasePath] - copy keeping chapters from..end (chapter's own pages, book page numbers) -> .indd .idml .pdf
#include "lib.jsxinc"
try{loadCfg(arguments[0]);var N=Number(arguments[1]),base=arguments[2],doc=workDoc(),st=mainStory(doc),ps=st.paragraphs.everyItem().getElements(),s=chapterStart(ps,N);
if(s<0)throw Error('chapter not found');var off=pageOff(ps[s]),num=Number(doc.pages[off].name),tmp=File(base+'_tmp.indd');doc.saveACopy(tmp);
var cd=app.open(tmp,false),cs=mainStory(cd),a=cs.paragraphs[s].insertionPoints[0].index;if(a>0)cs.characters.itemByRange(0,a-1).remove();for(var q=off-1;q>=0;q--)cd.pages[q].remove();cd.recompose();
cd.sections[0].continueNumbering=false;cd.sections[0].pageNumberStart=num;cd.save(File(base+'.indd'));cd.exportFile(ExportFormat.INDESIGN_MARKUP,File(base+'.idml'));
app.pdfExportPreferences.pageRange=PageRange.ALL_PAGES;cd.exportFile(ExportFormat.PDF_TYPE,File(base+'.pdf'),false,app.pdfExportPresets.itemByName('[High Quality Print]'));
var r='pages '+cd.pages[0].name+'-'+cd.pages[-1].name+' ('+cd.pages.length+') overset='+cs.overflows;cd.close(SaveOptions.NO);tmp.remove();r;}catch(e){'ERROR line '+e.line+': '+e.message}
