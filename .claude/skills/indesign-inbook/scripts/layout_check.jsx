// layout_check.jsx args:[cfg, fromChapter] - read-only: captions split from figures, stranded headings, low-fill pages, forced
// line breaks, overset, figures rotated.
#include "lib.jsxinc"
try{loadCfg(arguments[0]);var doc=workDoc(),st=mainStory(doc),ps=st.paragraphs.everyItem().getElements(),tx=st.paragraphs.everyItem().contents;
var s=Math.max(0,chapterStart(ps,Number(arguments[1]))),o=[],nf=0,H1=CFG.styles.h1,H2=CFG.styles.h2;
for(var i=s;i<ps.length-1;i++){var c=tx[i],sn=ps[i].appliedParagraphStyle.name;
 if(c.indexOf('\uFFFC')>=0&&c.replace(/[\uFFFC\r\s]/g,'')===''){nf++;if(/^(Figure|Table) \d/.test(tx[i+1])&&pageName(ps[i])!=pageName(ps[i+1]))o.push('CAPTION SPLIT p'+pageName(ps[i])+' '+tx[i+1].substr(0,40));
   var g=ps[i].allGraphics;if(g.length&&g[0].parent.rotationAngle!=0)o.push('ROTATED p'+pageName(ps[i]));}
 if((sn==H1||sn==H2)&&tx[i+1].replace(/[\r\s]/g,'')!==''&&pageName(ps[i].characters[-1])!=pageName(ps[i+1]))o.push('STRANDED HEADING p'+pageName(ps[i])+' '+c.substr(0,40));
 if(c.indexOf('\n')>=0&&sn!=CFG.styles.title)o.push('FORCED BREAK p'+pageName(ps[i])+' '+c.substr(0,30));}
var from=pageOff(ps[s]),low=[];for(var q=from;q<doc.pages.length;q++){var pg=doc.pages[q],f=pg.textFrames;for(var z=0;z<f.length;z++){if(f[z].parentStory!=st||!f[z].lines.length)continue;var b=f[z].geometricBounds,fill=Math.round((f[z].lines[-1].baseline-b[0])/(b[2]-b[0])*100);if(fill<55)low.push(pg.name+':'+fill+'%');}}
'figures '+nf+' | overset='+st.overflows+'\n'+(o.join('\n')||'no caption/heading problems')+'\nlow-fill pages (<55%, check chapter ends): '+low.join(' ');}
catch(e){'ERROR line '+e.line+': '+e.message}
