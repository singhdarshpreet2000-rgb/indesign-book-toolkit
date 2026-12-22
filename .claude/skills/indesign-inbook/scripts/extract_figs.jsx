// extract_figs.jsx args:[cfg, chapter, outDir] - export each captioned figure image of the chapter and re-embed it.
// Prints: key <TAB> paraIndex <TAB> file <TAB> status
#include "lib.jsxinc"
var o=[];
try{loadCfg(arguments[0]);var N=arguments[1],dir=Folder(arguments[2]),st=mainStory(workDoc()),FIG=new RegExp(CFG.patterns.figureCaption);dir.create();
var ps=st.paragraphs.everyItem().getElements(),tx=st.paragraphs.everyItem().contents;
for(var i=0;i<ps.length-1;i++){if(tx[i].indexOf('\uFFFC')<0)continue;var m=tx[i+1].match(FIG);if(!m||m[2].split('.')[0]!=N)continue;
 var g=ps[i].allGraphics;if(!g.length)continue;var G=g[0],L=G.itemLink,name=L.name,how='linked';
 if(L.status==LinkStatus.LINK_EMBEDDED){L.unembed(dir);G.itemLink.unlink();how='embedded';}
 else{var src=File(L.filePath);if(src.exists)src.copy(dir.fsName+'/'+name);else how='MISSING LINK';}
 o.push('fig'+m[2].replace('.','_')+'\t'+i+'\t'+name+'\t'+how);}
DOCX.save();o.join('\n');}catch(e){'ERROR line '+e.line+': '+e.message+'\n'+o.join('\n')}
