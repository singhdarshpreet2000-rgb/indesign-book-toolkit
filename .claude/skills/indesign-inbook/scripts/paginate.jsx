// paginate.jsx args:[cfg, add|trim, count] - add pages with NEW threaded frames at the end, or remove empty trailing pages.
// Never duplicates a frame (that duplicates the story) and never reads story.overflows inside a loop.
#include "lib.jsxinc"
try{loadCfg(arguments[0]);var mode=arguments[1],doc=workDoc(),st=mainStory(doc);doc.textPreferences.smartTextReflow=false;
var tc=st.textContainers,msg='';
if(mode=='add'){var n=parseInt(arguments[2]||'20',10),last=tc[tc.length-1],B=last.geometricBounds,A=tc[tc.length-2].geometricBounds,M=last.parentPage.appliedMaster;
 for(var i=0;i<n;i++){var pg=doc.pages.add(LocationOptions.AT_END);if(M)pg.appliedMaster=M;var f=pg.textFrames.add({geometricBounds:(i%2==0)?A:B});f.textFramePreferences.textColumnCount=1;last.nextTextFrame=f;last=f;}msg='added '+n;}
else{var k=tc.length-1;while(k>0&&!tc[k].characters.length)k--;var off=tc[k].parentPage.documentOffset,n=0;
 for(var i=doc.pages.length-1;i>off;i--){var it=doc.pages[i].pageItems.everyItem().getElements(),ok=true;for(var q=0;q<it.length;q++)if(!(it[q] instanceof TextFrame&&it[q].parentStory.id==st.id&&!it[q].characters.length)){ok=false;break;}if(ok){doc.pages[i].remove();n++;}}msg='removed '+n;}
doc.save();msg+' pages; total '+doc.pages.length+'; overset='+st.overflows;}catch(e){'ERROR line '+e.line+': '+e.message}
