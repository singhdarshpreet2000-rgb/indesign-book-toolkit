// build_chapter.jsx  args: [docFullPath, chapterJsonPath, imagesDir, reportPath]
// Replaces the body of chapter N (keeps the chapter-number table, chapter head paragraph and the
// page-break paragraph before the next chapter) with blocks from chapter.json, then adds/removes
// threaded pages inside the chapter so the next chapter still starts on its own opener page.
#target indesign
var __result;
try{
function q(s){return '"'+String(s).replace(/\\/g,'\\\\').replace(/"/g,'\\"').replace(/[\r\n\t]/g,' ')+'"';}
function J(o){if(o===null||o===undefined)return 'null';if(typeof o==='number'||typeof o==='boolean')return String(o);if(typeof o==='string')return q(o);
 if(o instanceof Array){var a=[];for(var i=0;i<o.length;i++)a.push(J(o[i]));return '['+a.join(',')+']';}var r=[];for(var k in o)if(o.hasOwnProperty(k))r.push(q(k)+':'+J(o[k]));return '{'+r.join(',')+'}';}
function readText(p){var f=File(p);f.encoding='UTF-8';f.open('r');var s=f.read();f.close();return s;}

var docPath=arguments[0], dataPath=arguments[1], imgDir=arguments[2], reportPath=arguments[3];
var data=eval('('+readText(dataPath)+')');
var N=data.chapter, blocks=data.blocks;
var report={chapter:N,log:[],images:[]};
function log(s){report.log.push(String(s));}

var doc=null,f=File(docPath);
for(var i=0;i<app.documents.length;i++){try{if(app.documents[i].fullName.fsName==f.fsName)doc=app.documents[i];}catch(e){}}
if(!doc){app.scriptPreferences.userInteractionLevel=UserInteractionLevels.NEVER_INTERACT;doc=app.open(f,true);app.scriptPreferences.userInteractionLevel=UserInteractionLevels.INTERACT_WITH_ALL;}
app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;
doc.viewPreferences.horizontalMeasurementUnits=MeasurementUnits.POINTS;doc.viewPreferences.verticalMeasurementUnits=MeasurementUnits.POINTS;
doc.textPreferences.smartTextReflow=false;
report.pagesBefore=doc.pages.length;

// ---- locate main story and chapter range
var st=null,maxLen=0;for(i=0;i<doc.stories.length;i++){var L=doc.stories[i].characters.length;if(L>maxLen){maxLen=L;st=doc.stories[i];}}
function chapterParas(){var res=[],P=st.paragraphs.everyItem().appliedParagraphStyle;for(var k=0;k<P.length;k++)if(P[k].name=='Chapter no')res.push(k);return res;}
var cps=chapterParas();
var a=cps[N-1], b=cps[N]; // paragraph indices
if(a===undefined) throw Error('chapter '+N+' not found');
var P=st.paragraphs;
if(P[a+1].appliedParagraphStyle.name!='Chapter head') throw Error('para after Chapter no is not Chapter head');
var brk=P[b-1];
if(brk.contents!='\r' || brk.startParagraph!=StartParagraph.NEXT_PAGE) throw Error('expected empty page-break paragraph before next chapter; got '+brk.contents.length);
// chapter number table check
var cnt=P[a].tables[0]; if(cnt && String(cnt.cells[1].contents)!=String(N)) log('WARN chapter-number table shows '+cnt.cells[1].contents);
var openFrame=P[b].parentTextFrames[0];           // next chapter's opener frame
var openPage=openFrame.parentPage;
log('chapter '+N+' paras '+a+'..'+(b-1)+', next opener on page '+openPage.name);

// chapter head text (replace contents, keep paragraph)
var headTxt=''; for(i=0;i<blocks.length;i++)if(blocks[i].kind=='chapter_head'){for(var r=0;r<blocks[i].runs.length;r++)headTxt+=blocks[i].runs[r][0];}
if(headTxt){var hp=P[a+1];var hr=hp.characters.itemByRange(0,hp.characters.length-2);
  var cur=String(hr.contents).replace(/\s+$/,''); if(cur!=headTxt){hr.contents=headTxt+' ';log('chapter head changed: '+cur+' -> '+headTxt);} }

// ---- delete old body
var first=P[a+2].characters[0], last=P[b-2].characters[-1];
var startIdx=first.index;
st.characters.itemByRange(first,last).remove();
log('deleted old body');

// ---- helpers
var idx=startIdx;
function fs(bold,ital,base){ if(bold&&ital)return 'Bold Italic'; if(bold)return 'Bold'; if(ital)return 'Italic'; return base||'Regular'; }
function fmtRuns(container,start,runs,baseRegular){
  var off=start;
  for(var k=0;k<runs.length;k++){var t=runs[k][0];var n=t.length;if(!n)continue;
    var rg=container.characters.itemByRange(off,off+n-1);
    var want=fs(runs[k][1],runs[k][2],baseRegular);
    if(want!=baseRegular){try{rg.fontStyle=want;}catch(e){log('fontStyle '+want+' failed: '+e);}}
    if(runs[k][3])rg.position=Position.SUPERSCRIPT; if(runs[k][4])rg.position=Position.SUBSCRIPT;
    off+=n;}
}
function runsText(runs){var s='';for(var k=0;k<runs.length;k++)s+=runs[k][0];return s;}
function addPara(style,prefix,runs){
  var body=runsText(runs), txt=prefix+body;
  st.insertionPoints[idx].contents=txt+'\r';
  var p=st.characters[idx].paragraphs[0];
  p.applyParagraphStyle(doc.paragraphStyles.itemByName(style),true);
  var base=String(p.fontStyle);
  fmtRuns(st,idx+prefix.length,runs,base);
  idx+=txt.length+1;
  return p;
}
var textW=(function(){var g=openFrame.geometricBounds;return g[3]-g[1];})();
report.textWidth=textW;

function placeFigure(blk){
  st.insertionPoints[idx].contents='\r';
  var p=st.characters[idx].paragraphs[0];
  p.applyParagraphStyle(doc.paragraphStyles.itemByName('Table head'),true);
  p.justification=Justification.CENTER_ALIGN; p.spaceBefore=6; p.spaceAfter=0; p.keepWithNext=1;
  var file=File(imgDir+'/'+blk.file);
  st.insertionPoints[idx].place(file);
  var p2=st.characters[idx].paragraphs[0];
  var g=p2.allGraphics[p2.allGraphics.length-1];
  var rect=g.parent;
  var nw=blk.px_w, nh=blk.px_h;
  var W=blk.width||Math.min(310,textW), maxH=260;
  if(W*nh/nw>maxH)W=maxH*nw/nh;
  var H=W*nh/nw;
  var ppi=g.actualPpi; var natW=nw/ppi[0]*72;
  var pct=W/natW*100;
  g.horizontalScale=pct; g.verticalScale=pct;
  rect.fit(FitOptions.FRAME_TO_CONTENT);
  rect.strokeWeight=0.5; rect.strokeColor=doc.swatches.itemByName('Black');
  report.images.push({file:blk.file,width:Math.round(W),height:Math.round(H),effectivePpi:Math.round(nw/(W/72))});
  idx+=2;
}

function addTable(blk){
  st.insertionPoints[idx].contents='\r';
  var p=st.characters[idx].paragraphs[0];
  p.applyParagraphStyle(doc.paragraphStyles.itemByName('Body left'),true);
  var rows=blk.rows, ncol=blk.grid_pt.length, hdr=blk.header_rows||0;
  var t=st.insertionPoints[idx].tables.add({headerRowCount:hdr,bodyRowCount:rows.length-hdr,columnCount:ncol});
  // column widths proportional to Word grid, total = text width
  var tot=0;for(var c=0;c<ncol;c++)tot+=blk.grid_pt[c];
  var TW=323.25;
  // column widths: Word proportions, but every column at least 34 pt (long words), total = TW
  var w=[],minW=Math.min(34,TW/ncol),fixed=0,free=0;for(c=0;c<ncol;c++)w.push(blk.grid_pt[c]/tot*TW);
  for(var it=0;it<5;it++){fixed=0;free=0;for(c=0;c<ncol;c++){if(w[c]<=minW){w[c]=minW;fixed+=minW;}else free+=w[c];}
    for(c=0;c<ncol;c++)if(w[c]>minW)w[c]=w[c]/free*(TW-fixed);}
  var minCol=9999;for(c=0;c<ncol;c++){t.columns[c].width=w[c];minCol=Math.min(minCol,blk.grid_pt[c]/tot*TW);}
  var narrow=minCol<45, fsz=blk.font_size||(narrow?8:null), ins=narrow?2.5:4;
  var cs=doc.cellStyles.itemByName('Cell Style 1');
  var merges=[];
  for(var r=0;r<rows.length;r++){
    var col=0;
    for(var k=0;k<rows[r].length;k++){
      var cell=rows[r][k], ce=t.rows[r].cells[col];
      var paras=cell.paras, txt=[];for(var q2=0;q2<paras.length;q2++)txt.push(runsText(paras[q2]));
      ce.contents=txt.join('\r');
      ce.appliedCellStyle=cs;
      ce.texts[0].applyParagraphStyle(doc.paragraphStyles.itemByName('Table'),true);
      var off=0;for(q2=0;q2<paras.length;q2++){fmtRuns(ce.texts[0],off,paras[q2],'Regular');off+=txt[q2].length+1;}
      if(r<hdr){ce.texts[0].fontStyle='Bold';}
      var numeric=/^[\s\-\u2212+]*[\d.,]+\s*%?\s*$/.test(txt.join(''));
      ce.texts[0].justification=((r<hdr&&ncol>2)||(numeric&&ncol>2))?Justification.CENTER_ALIGN:Justification.LEFT_ALIGN;
      ce.texts[0].hyphenation=true;
      if(fsz){ce.texts[0].pointSize=fsz;ce.texts[0].leading=fsz+1.5;}
      ce.topInset=ins;ce.bottomInset=ins;ce.leftInset=ins;ce.rightInset=ins;
      ce.verticalJustification=VerticalJustification.TOP_ALIGN;
      ce.topEdgeStrokeWeight=ce.bottomEdgeStrokeWeight=ce.leftEdgeStrokeWeight=ce.rightEdgeStrokeWeight=0.75;
      ce.topEdgeStrokeColor=ce.bottomEdgeStrokeColor=ce.leftEdgeStrokeColor=ce.rightEdgeStrokeColor=doc.swatches.itemByName('Black');
      if(cell.span>1)merges.push([r,col,col+cell.span-1]);
      col+=cell.span;
    }
  }
  for(var m=merges.length-1;m>=0;m--){var mr=merges[m];t.rows[mr[0]].cells[mr[1]].merge(t.rows[mr[0]].cells[mr[2]]);}
  t.spaceBefore=4;t.spaceAfter=-4;
  tablesBuilt.push(t);
  idx+=2;
  return t;
}

// ---- insert new blocks
var tablesBuilt=[];
var counts={para:0,figure:0,table:0,caption:0};
for(i=0;i<blocks.length;i++){
  var B=blocks[i];
  if(B.kind=='chapter_no'||B.kind=='chapter_head')continue;
  if(B.kind=='para'){
    var prefix=B.bullet?B.bullet+' \t':(B.label?B.label+'\t':'');
    var p=addPara(B.style,prefix,B.runs);
    if(B.spaceBefore!==undefined)p.spaceBefore=B.spaceBefore;
    if(B.list=='numbered'){p.bulletsAndNumberingListType=ListType.NUMBERED_LIST;p.firstLineIndent=-18;p.leftIndent=18;p.numberingContinue=!B.restart;if(B.restart)p.numberingStartAt=1;}
    if(B.style=='Subhead-1'||B.style=='Subhead-2')p.keepWithNext=2;
    counts.para++;
  } else if(B.kind=='caption'){
    var p=addPara('Table head','',B.runs);
    if(B.of=='figure'){p.justification=Justification.LEFT_JUSTIFIED;p.spaceBefore=6;p.spaceAfter=4;}
    else {p.keepWithNext=1;}
    counts.caption++;
  } else if(B.kind=='figure'){placeFigure(B);counts.figure++;}
  else if(B.kind=='table'){addTable(B);counts.table++;}
}
report.counts=counts;
// shrink tables whose cells still hide text (deterministic: 0.5 pt steps down to 7 pt)
doc.recompose();
report.tableFont=[];
for(var ti=0;ti<tablesBuilt.length;ti++){var T=tablesBuilt[ti],sz=T.cells[0].texts[0].pointSize;
  function anyOver(){for(var ci=0;ci<T.cells.length;ci++)if(T.cells[ci].overflows)return true;return false;}
  while(anyOver()&&sz>7){sz-=0.5;T.cells.everyItem().texts[0].pointSize=sz;T.cells.everyItem().texts[0].leading=sz+1.5;doc.recompose();}
  report.tableFont.push(sz);}
// remove the empty paragraph mark left at idx if the previous block ended with \r and break para follows (nothing to do: break para kept)

// ---- pagination: chapter must end before the next chapter's opener page
function frameOf(ch){var tf=ch.parentTextFrames;return tf.length?tf[0]:null;}
var master=openFrame.previousTextFrame.parentPage.appliedMaster;
var openOff=function(){return openFrame.parentPage.documentOffset;};
var added=0,removed=0,guard=0,storyCount0=doc.stories.length;
while(guard++<60){
  doc.recompose();
  st=openFrame.parentStory;
  var lf=frameOf(st.characters[idx-1]);
  var lastOff=lf?lf.parentPage.documentOffset:99999;
  var prevF=openFrame.previousTextFrame;
  if(lastOff>=openOff()){ // grew: add one page (chapter master) before the opener, threaded into the story
    var pg=prevF.parentPage;
    var np=doc.pages.add(LocationOptions.AFTER,pg);
    np.appliedMaster=master;
    var pb=pg.bounds,fb=prevF.geometricBounds,nb=np.bounds;
    var nf=np.textFrames.add({geometricBounds:[nb[0]+(fb[0]-pb[0]),nb[1]+(fb[1]-pb[1]),nb[0]+(fb[2]-pb[0]),nb[1]+(fb[3]-pb[1])]});
    try{nf.textFramePreferences.properties=prevF.textFramePreferences.properties;}catch(e){}
    prevF.nextTextFrame=nf; // InDesign inserts nf into the thread between prevF and openFrame
    added++; continue;
  }
  // shrank: the break paragraph must sit in the opener frame; drop empty pages in front of it
  var bf=frameOf(st.characters[idx]);
  if(bf && bf.id!=openFrame.id && prevF.id!=lf.id){
    var before=prevF.previousTextFrame, pp=prevF.parentPage;
    before.nextTextFrame=openFrame; pp.remove(); removed++; continue;
  }
  break;
}
if(doc.stories.length!=storyCount0) log('WARN story count changed '+storyCount0+' -> '+doc.stories.length);
// table cells with hidden (overset) text
var cellOver=[];for(var ti=0;ti<tablesBuilt.length;ti++){var cc=tablesBuilt[ti].cells;for(var ci=0;ci<cc.length;ci++)if(cc[ci].overflows)cellOver.push('table'+(ti+1)+' r'+cc[ci].parentRow.index+' c'+cc[ci].parentColumn.index);}
report.cellOverflows=cellOver;
doc.recompose();
st=openFrame.parentStory;
report.pagesAdded=added;report.pagesRemoved=removed;report.pagesAfter=doc.pages.length;
report.storyOverflows=st.overflows;
var firstPage=st.paragraphs[a].parentTextFrames[0].parentPage;
var lastPage=st.characters[idx-1].parentTextFrames[0].parentPage;
report.chapterPages=[firstPage.name,lastPage.name];report.chapterPageOffsets=[firstPage.documentOffset,lastPage.documentOffset];
report.nextChapterOpener=openFrame.parentPage.name;
report.mainStoryId=st.id;
report.endIdx=idx;report.startIdx=startIdx;
// overset text in any frame on chapter pages / missing links
var miss=[];for(i=0;i<doc.links.length;i++){var lk=doc.links[i];if(lk.status==LinkStatus.LINK_MISSING&&String(lk.filePath).indexOf(imgDir)>=0)miss.push(lk.name);}
report.missingNewLinks=miss;
doc.save();
var fo=File(reportPath);fo.encoding='UTF-8';fo.open('w');fo.write(J(report));fo.close();
__result='built: '+J(counts)+' added='+added+' removed='+removed+' pages '+report.chapterPages.join('-');
}catch(e){__result='ERROR line '+(e.line-3)+': '+e.message;}
__result;
