// profile_book.jsx  args: [inddPath, outJsonPath]
// Opens the document (if not already open), dumps styles, geometry, chapter map and per-chapter detail.
function q(s){return '"'+String(s).replace(/\\/g,'\\\\').replace(/"/g,'\\"').replace(/[\r\n\t]/g,' ').replace(/[\u0000-\u001f]/g,' ')+'"';}
function J(o){
  if(o===null||o===undefined) return 'null';
  if(typeof o==='number'||typeof o==='boolean') return String(o);
  if(typeof o==='string') return q(o);
  if(o instanceof Array){var a=[];for(var i=0;i<o.length;i++)a.push(J(o[i]));return '['+a.join(',')+']';}
  var r=[];for(var k in o){if(o.hasOwnProperty(k))r.push(q(k)+':'+J(o[k]));}return '{'+r.join(',')+'}';
}
function safe(f){try{return f();}catch(e){return null;}}
function nm(x){return safe(function(){return x.name;});}

var inPath=arguments[0], outPath=arguments[1];
var doc=null, f=File(inPath);
for(var i=0;i<app.documents.length;i++){ if(app.documents[i].saved && app.documents[i].fullName.fsName==f.fsName) doc=app.documents[i]; }
if(!doc){ app.scriptPreferences.userInteractionLevel=UserInteractionLevels.NEVER_INTERACT; doc=app.open(f,true); app.scriptPreferences.userInteractionLevel=UserInteractionLevels.INTERACT_WITH_ALL; }
app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;

var out={doc:doc.name,pages:doc.pages.length};
var dp=doc.documentPreferences, mp=doc.pages[0].marginPreferences;
out.page={w:dp.pageWidth,h:dp.pageHeight,facing:dp.facingPages,margins:{t:mp.top,b:mp.bottom,inner:mp.left,outer:mp.right,cols:mp.columnCount,gutter:mp.columnGutter}};
out.masters=[];for(i=0;i<doc.masterSpreads.length;i++)out.masters.push(doc.masterSpreads[i].name);

out.paraStyles=[];
var ps=doc.allParagraphStyles;
for(i=0;i<ps.length;i++){var p=ps[i];out.paraStyles.push(safe(function(){return {name:p.name,font:p.appliedFont.name||String(p.appliedFont),style:p.fontStyle,size:p.pointSize,lead:String(p.leading),just:String(p.justification),fi:p.firstLineIndent,li:p.leftIndent,sb:p.spaceBefore,sa:p.spaceAfter,based:nm(p.basedOn),next:nm(p.nextStyle),startPara:String(p.startParagraph),bullets:String(p.bulletsAndNumberingListType),caps:String(p.capitalization),color:nm(p.fillColor)};})||{name:p.name});}
out.charStyles=[];var cs=doc.allCharacterStyles;for(i=0;i<cs.length;i++)out.charStyles.push({name:cs[i].name,fs:String(safe(function(){return cs[i].fontStyle;}))});
out.objStyles=[];var os=doc.allObjectStyles;for(i=0;i<os.length;i++)out.objStyles.push(os[i].name);
out.tableStyles=[];var ts=doc.allTableStyles;for(i=0;i<ts.length;i++)out.tableStyles.push(ts[i].name);
out.cellStyles=[];var cl=doc.allCellStyles;for(i=0;i<cl.length;i++)out.cellStyles.push(cl[i].name);

// stories
out.stories=[];
var mainStory=null,maxLen=0;
for(i=0;i<doc.stories.length;i++){var s=doc.stories[i];var L=s.characters.length;if(L>maxLen){maxLen=L;mainStory=s;}
  if(L>2000)out.stories.push({idx:i,id:s.id,len:L,frames:s.textContainers.length,overflow:s.overflows});}
out.mainStoryId=mainStory.id;

// chapter map: paragraphs styled "Chapter no"
out.chapters=[];
var paras=mainStory.paragraphs;
var styleSeq=[];
for(i=0;i<paras.length;i++){
  var pr=paras[i]; var sn=pr.appliedParagraphStyle.name;
  if(sn=='Chapter no'||sn=='Chapter head'){
    var pg=safe(function(){return pr.parentTextFrames[0].parentPage.name;});
    out.chapters.push({para:i,style:sn,text:pr.contents.substr(0,80),page:pg,charIndex:pr.index});
  }
}
// detail for chapters 8,9,10 region
function chapStart(n){var k2=0;for(var k=0;k<out.chapters.length;k++){var c=out.chapters[k];if(c.style=='Chapter no'){k2++;if(k2==n)return c.para;}}return -1;}
var target=parseInt(arguments[2]||'9',10);
var a=chapStart(target), b=chapStart(target+1);
out.target={n:target,startPara:a,endPara:b};
var det=[];
if(a>=0){
  for(i=Math.max(0,a-1);i<(b>0?b+1:paras.length)&&i<a+400;i++){
    var pr2=paras[i];
    var e={i:i,style:pr2.appliedParagraphStyle.name,text:pr2.contents.substr(0,70)};
    e.page=safe(function(){return pr2.parentTextFrames[0].parentPage.name;});
    var g=pr2.allGraphics; if(g.length){e.graphics=[];for(var gi=0;gi<g.length;gi++){var gg=g[gi],fr=gg.parent;e.graphics.push(safe(function(){var gb=fr.geometricBounds;return {link:gg.itemLink?gg.itemLink.name:null,frameW:gb[3]-gb[1],frameH:gb[2]-gb[0],objStyle:nm(fr.appliedObjectStyle),anchored:String(fr.anchoredObjectSettings.anchoredPosition),scale:[gg.horizontalScale,gg.verticalScale],ppi:String(gg.effectivePpi)};}));}}
    if(pr2.tables.length){e.tables=[];for(var ti=0;ti<pr2.tables.length;ti++){var t=pr2.tables[ti];e.tables.push(safe(function(){return {rows:t.rows.length,cols:t.columns.length,hdr:t.headerRowCount,style:nm(t.appliedTableStyle),w:t.width,cell0Style:nm(t.cells[0].appliedCellStyle),cell0Para:t.cells[0].paragraphs.length?t.cells[0].paragraphs[0].appliedParagraphStyle.name:null,bodyPara:t.cells.length>t.columns.length&&t.cells[t.columns.length].paragraphs.length?t.cells[t.columns.length].paragraphs[0].appliedParagraphStyle.name:null};}));}}
    // character styles used
    var tr=pr2.textStyleRanges, csu={};for(var r=0;r<tr.length;r++){var cn=tr[r].appliedCharacterStyle.name;if(cn!='[None]')csu[cn]=1;var fsn=safe(function(){return tr[r].fontStyle;});if(fsn&&fsn!='Regular')csu['fs:'+fsn]=1;}
    var cl2=[];for(var kk in csu)cl2.push(kk); if(cl2.length)e.chars=cl2;
    det.push(e);
  }
}
out.detail=det;
// page-level items on target chapter pages that are not in main story (floating frames)
out.floating=[];
if(a>=0){
  var p1=parseInt(paras[a].parentTextFrames[0].parentPage.documentOffset,10);
  var p2=b>0?paras[b].parentTextFrames[0].parentPage.documentOffset:doc.pages.length-1;
  out.target.pageOffsets=[p1,p2];
  for(var pi=p1;pi<=p2;pi++){var pg2=doc.pages[pi];out.floating.push({page:pg2.name,master:nm(pg2.appliedMaster),items:pg2.pageItems.length,frames:pg2.textFrames.length,rects:pg2.rectangles.length});}
}
var fo=File(outPath);fo.encoding='UTF-8';fo.open('w');fo.write(J(out));fo.close();
'ok pages='+doc.pages.length+' chapters='+out.chapters.length+' target='+a+'-'+b;
