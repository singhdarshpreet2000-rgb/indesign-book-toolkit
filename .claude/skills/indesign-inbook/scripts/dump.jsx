// dump.jsx args:[cfg, work|reference, fromChapter, toChapter, prefix] - read-only TSVs: _paras, _figs, _tables, _pages
#include "lib.jsxinc"
function cl(s){return s.replace(/\r/g,'').replace(/\n/g,'<LF>').replace(/\t/g,'<T>').replace(/\uFFFC/g,'<IMG>').replace(/\u0016/g,'<TBL>');}
function r(x){return Math.round(x*10)/10;}
try{loadCfg(arguments[0]);var doc=arguments[1]=='reference'?openDoc(CFG.reference):workDoc(),st=mainStory(doc),A=Number(arguments[2]),B=Number(arguments[3]),pre=arguments[4];
var ps=st.paragraphs.everyItem().getElements(),tx=st.paragraphs.everyItem().contents,s=chapterStart(ps,A),e=chapterStart(ps,B+1);if(s<0)throw Error('chapter '+A+' not found');if(e<0)e=ps.length;
var P=['idx\tpage\tstyle\tfont\tsize\tsb\tsa\tjust\tli\tfi\tkwn\tstart\ttext'],F=['idx\tpage\tframeW\tframeH\trot\tstroke\tcaption'],T=['idx\tpage\trows\tcols\twidth\theaderType\trow0fill\tbodyFont\tbodySize\tinsets\tstroke\tfirstCell'],G=['page\tmaster\tfill%\tfirstText'];
for(var i=s;i<e;i++){var p=ps[i],c=p.characters[0],fn='',sz='';try{fn=c.appliedFont.name.replace('\t',' ');sz=c.pointSize;}catch(x){}
 P.push([i,pageName(p),p.appliedParagraphStyle.name,fn,sz,p.spaceBefore,p.spaceAfter,p.justification,p.leftIndent,p.firstLineIndent,p.keepWithNext,p.startParagraph,cl(tx[i].substr(0,90))].join('\t'));
 var g=p.allGraphics;for(var k=0;k<g.length;k++){var Fr=g[k].parent,fb=[0,0,0,0];try{fb=Fr.geometricBounds;}catch(x){}F.push([i,pageName(p),r(fb[3]-fb[1]),r(fb[2]-fb[0]),Fr.rotationAngle,Fr.strokeWeight,cl((tx[i+1]||'').substr(0,50))].join('\t'));}
 for(var k=0;k<p.tables.length;k++){var Tb=p.tables[k],C=Tb.cells.everyItem().getElements(),bc=C.length>Tb.columns.length?C[Tb.columns.length]:C[0],bf='',bs='';try{bf=bc.characters[0].appliedFont.name.replace('\t',' ');bs=bc.characters[0].pointSize;}catch(x){}
  T.push([i,pageName(p),Tb.rows.length,Tb.columns.length,r(Tb.width),Tb.rows[0].rowType,swName(C[0].fillColor),bf,bs,C[0].topInset+','+C[0].leftInset,C[0].topEdgeStrokeWeight,cl(cellText(C[0]).substr(0,40))].join('\t'));}}
var a=pageOff(ps[s]),z=a;for(var i=e-1;i>=s;i--){z=pageOff(ps[i]);if(z>=0)break;}
for(var q=a;q<=z;q++){var pg=doc.pages[q],fs=pg.textFrames;var fill='',first='';for(var j=0;j<fs.length;j++){if(fs[j].parentStory!=st||!fs[j].lines.length)continue;var gb=fs[j].geometricBounds;fill=Math.round((fs[j].lines[-1].baseline-gb[0])/(gb[2]-gb[0])*100);first=cl(fs[j].paragraphs[0].contents.substr(0,40));}
 G.push([pg.name,(pg.appliedMaster?pg.appliedMaster.name:'None'),fill,first].join('\t'));}
writeText(pre+'_paras.tsv',P.join('\n'));writeText(pre+'_figs.tsv',F.join('\n'));writeText(pre+'_tables.tsv',T.join('\n'));writeText(pre+'_pages.tsv',G.join('\n'));
'paragraphs '+(P.length-1)+', figures '+(F.length-1)+', tables '+(T.length-1)+', pages '+(G.length-1);}catch(e){'ERROR line '+e.line+': '+e.message}
