// verify_text.jsx args:[cfg, originalCopy.indd] - word-for-word: main story + every table cell (texts[0], so overset cells count).
// Allowed edits are normalised through cfg.verifyIgnore: list of regex strings removed from BOTH sides (after whitespace removal).
#include "lib.jsxinc"
try{loadCfg(arguments[0]);var work=workDoc(),f=File(arguments[1]),was=false;for(var i=0;i<app.documents.length;i++)try{if(app.documents[i].fullName.fsName==f.fsName)was=true;}catch(x){}
var od=was?openDoc(arguments[1]):app.open(f,false),a=mainStory(od),b=mainStory(work);
function clean(s){s=norm(s).replace(/(Figure|Fig\.?)(\d+\.\d+)[:.]?/g,'Fig$2').replace(/Chapter\d+:/g,'');var ig=CFG.verifyIgnore||[];for(var i=0;i<ig.length;i++)s=s.replace(new RegExp(ig[i],'g'),'');return s;}
function cells(st){var out='',ps=st.paragraphs.everyItem().getElements();for(var i=0;i<ps.length;i++){if(isBanner(ps[i]))continue;for(var k=0;k<ps[i].tables.length;k++){var C=ps[i].tables[k].cells.everyItem().getElements();for(var q=0;q<C.length;q++)out+=cellText(C[q])+'|';}}return out;}
function line(n,x,y){if(x==y)return n+': '+x.length+' chars PASS';var i=0;while(i<x.length&&x.charAt(i)==y.charAt(i))i++;return n+': FAIL at '+i+'\n  orig  "'+x.substr(Math.max(0,i-40),90)+'"\n  final "'+y.substr(Math.max(0,i-40),90)+'"';}
var A=clean(a.contents),B=clean(b.contents),r=line('main story',A,B)+'\n'+line('table cells',clean(cells(a)),clean(cells(b)))+'\ngraphics '+a.allGraphics.length+' -> '+b.allGraphics.length+', tables '+a.tables.length+' -> '+b.tables.length;
if(!was)od.close(SaveOptions.NO);r;}catch(e){'ERROR line '+e.line+': '+e.message}
