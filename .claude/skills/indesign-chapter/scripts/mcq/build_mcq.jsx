// build_mcq.jsx  args: [docName, dataFile(.jsxinc), partTitle ('' = none), reportFile]
// Appends one MCQ chapter to the end of the main story of the open book document, in Chapter 1's format.
// Template objects (opener paragraphs, section boxes, answer-key box/table) are cloned from Chapter 1.
function safe(f){try{return f();}catch(e){return 'ERR '+e;}}
var DOCNAME=arguments[0], DATAFILE=arguments[1], PART=arguments[2], REPORT=arguments[3];
var doc=app.documents.itemByName(DOCNAME);
app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;
var df=File(DATAFILE); df.encoding='UTF-8'; df.open('r'); var DATA; eval(df.read()); df.close();
function CS(name){var a=doc.allCharacterStyles;for(var z=0;z<a.length;z++)if(a[z].name==name)return a[z];return doc.characterStyles[0];}
var LOG=[]; function log(s){LOG.push(s);}
var t0=new Date().getTime();
var TQ=doc.textPreferences.typographersQuotes; doc.textPreferences.typographersQuotes=false; // text goes in exactly as prepared
function MAIN(){


function mainStory(doc){var s=null,mx=-1;for(var z=0;z<doc.stories.length;z++){var L=doc.stories[z].characters.length;if(L>mx){mx=L;s=doc.stories[z];}}return s;} // longest story = the threaded chapter text
var st=mainStory(doc);
var AMASTER=doc.masterSpreads.itemByName('A-Master');
var RIGHT=PageSideOptions.RIGHT_HAND;

// ---------- geometry helpers (relative to page bounds, so ruler/zero point do not matter) ----------
function rel(item,page){var g=item.geometricBounds,b=page.bounds;return [g[0]-b[0],g[1]-b[1],g[2]-b[0],g[3]-b[1]];}
function abs(r,page){var b=page.bounds;return [r[0]+b[0],r[1]+b[1],r[2]+b[0],r[3]+b[1]];}
function bodyRel(side){ // most common body-frame geometry of Chapter 1 pages on this side
  var tally={},best=null,bc=0;
  for(var i=3;i<Math.min(doc.pages.length,77);i++){var p=doc.pages[i];if(p.side!=side||p.textFrames.length!=1)continue;
    var r=rel(p.textFrames[0],p);var k=r.join(',');tally[k]=(tally[k]||0)+1;if(tally[k]>bc){bc=tally[k];best=r;}}
  return best;}
var REL_R=bodyRel(RIGHT), REL_L=bodyRel(PageSideOptions.LEFT_HAND);
var P3=doc.pages[2], OPENER_ITEMS=[]; // decorations + frame of chapter-1 opener page
OPENER_ITEMS=P3.pageItems.everyItem().getElements();
var P1FRAME=doc.pages[0].textFrames[0];

function lastFrame(){return st.textContainers[st.textContainers.length-1];}
function newPage(master){var p=doc.pages.add(LocationOptions.AT_END);p.appliedMaster=master?master:NothingEnum.NOTHING;return p;}
function addBodyFrame(p){var tf=p.textFrames.add({geometricBounds:abs(p.side==RIGHT?REL_R:REL_L,p)});
  tf.textFramePreferences.insetSpacing=[0,0,0,0]; lastFrame().nextTextFrame=tf; return tf;}
function ensureFlow(){var n=0;st.recompose();
  while(st.overflows){var p=newPage(AMASTER);addBodyFrame(p);n++;if(n%5==0)st.recompose();else st.recompose();if(n>400)break;}
  return n;}

// ---------- pages before the chapter ----------
function lastUsedPage(){return lastFrame().parentPage;}
function startOnRecto(){ // after the last used page, the next page must be a right-hand page
  // delete any pages after the last used one (should not exist)
  var lp=lastUsedPage(); if(lp.side==RIGHT){newPage(null);} }
if(PART){
  startOnRecto();
  var pp=newPage(null); var f=P1FRAME.duplicate(); f.move(pp); f.geometricBounds=abs(rel(P1FRAME,doc.pages[0]),pp);
  var fs=f.parentStory; var last=fs.paragraphs[fs.paragraphs.length-1];
  last.characters.itemByRange(0,last.characters.length-1).contents=PART;
  newPage(null); // blank verso
  log('part title page '+pp.name+': '+PART);
}else{ startOnRecto(); }
var op=newPage(null);
for(i=0;i<OPENER_ITEMS.length;i++){var it=OPENER_ITEMS[i];
  if(safe(function(){return it.parentStory.id;})==st.id){var tf=op.textFrames.add({geometricBounds:abs(rel(it,P3),op)});tf.textFramePreferences.insetSpacing=[0,0,0,0];lastFrame().nextTextFrame=tf;}
  else{var d=it.duplicate();d.move(op);d.geometricBounds=abs(rel(it,P3),op);}}
log('opener page '+op.name);

// ---------- text ----------
function endsWithCR(){var c=st.characters;return c.length&&c[-1].contents=='\r';}
if(!endsWithCR())st.insertionPoints[-1].contents='\r';
var chapStartChar=st.characters.length;
function dupPara(p){ // duplicate paragraph p (with anchored tables) to the end of the story; return the new paragraph
  var before=st.characters.length; p.duplicate(LocationOptions.AFTER,st.insertionPoints[-1]);
  return st.characters[before].paragraphs[0];}
function setParaText(p,txt){var n=p.characters.length;var last=p.characters[-1].contents=='\r'?n-2:n-1;
  if(last>=0)p.characters.itemByRange(0,last).contents=txt;else p.insertionPoints[0].contents=txt;}

var T=st.tables; var TPL={chapno:T[0], topicFirst:T[1], topic:T[2], keyhead:T[4], key:T[5]};
var PARA0=st.paragraphs[0], PARA_HEAD=st.paragraphs[2], PARA_AUTH=st.paragraphs[3], PARA_ADD=st.paragraphs[4];

var opn=DATA.ops[0];
// opener: spacer, chapter-number box, title, authors, affiliations (cloned from Chapter 1)
var sp=dupPara(PARA0); sp.startParagraph=StartParagraph.NEXT_FRAME;
var cn=dupPara(TPL.chapno.storyOffset.paragraphs[0]); cn.tables[-1].cells[0].contents=opn.box;
var hd=dupPara(PARA_HEAD); setParaText(hd,opn.title);
var au=dupPara(PARA_AUTH); var atxt='';for(i=0;i<opn.authors.length;i++)atxt+=opn.authors[i][0]; setParaText(au,atxt);
au=st.characters[st.characters.length-1].paragraphs[0];
au.characters.itemByRange(0,au.characters.length-2).position=Position.NORMAL;
var pos=0;for(i=0;i<opn.authors.length;i++){var L=opn.authors[i][0].length;if(opn.authors[i][1])au.characters.itemByRange(pos,pos+L-1).position=Position.SUPERSCRIPT;pos+=L;}
var ad=dupPara(PARA_ADD); var lines=[],supAt=[];
for(i=0;i<opn.affs.length;i++)lines.push((opn.numbered?String(i+1):'')+opn.affs[i]);
if(opn.corr)lines.push((opn.star?'*':'')+'Corresponding author: '+opn.corr);
setParaText(ad,lines.join('\n'));
ad=st.characters[st.characters.length-1].paragraphs[0];
var all=ad.characters.itemByRange(0,ad.characters.length-2);
all.position=Position.NORMAL; all.fontStyle='Italic'; all.appliedCharacterStyle=doc.characterStyles[0];
pos=0;for(i=0;i<lines.length;i++){var ln=lines[i];
  if(opn.numbered&&i<opn.affs.length){var nl=String(i+1).length;var r=ad.characters.itemByRange(pos,pos+nl-1);r.applyCharacterStyle(CS('Word Imported List Style1'));r.fontStyle='Regular';r.position=Position.SUPERSCRIPT;}
  var k=ln.indexOf('Corresponding author');if(k>=0)ad.characters.itemByRange(pos+k,pos+k+'Corresponding author'.length-1).fontStyle='Bold Italic';
  pos+=ln.length+1;}

// body
var PARAS=[]; // {op, paraIndexFromEnd...} we record character start offsets
var INDENT=doc.paragraphStyles.itemByName('Indent'), INDENT1=doc.paragraphStyles.itemByName('Indent-1'), TABLE=doc.paragraphStyles.itemByName('Table');
var buf=[];
function flush(){ if(!buf.length)return;
  var start=st.characters.length; var s='';for(var j=0;j<buf.length;j++)s+=buf[j].t+'\r';
  st.insertionPoints[-1].contents=s;
  var off=start;
  for(j=0;j<buf.length;j++){var b=buf[j];var p=st.characters[off].paragraphs[0];
    p.applyParagraphStyle(INDENT,true);
    for(var q=0;q<b.b.length;q++)p.characters.itemByRange(b.b[q][0],b.b[q][0]+b.b[q][1]-1).fontStyle='Bold';
    PARAS.push({off:off,op:b}); off+=b.t.length+1;}
  buf=[];}
var firstBox=true, topicTables=[];
for(var n=1;n<DATA.ops.length;n++){var o=DATA.ops[n];
  if(o.op=='para'){buf.push(o);continue;}
  flush();
  if(o.op=='topic'){var tp=dupPara((o.first?TPL.topicFirst:TPL.topic).storyOffset.paragraphs[0]);var tb=tp.tables[-1];tb.cells[0].contents=o.t;topicTables.push(tb.id);}
  else if(o.op=='keyhead'){dupPara(TPL.keyhead.storyOffset.paragraphs[0]);}
  else if(o.op=='keytable'){var kp=dupPara(TPL.key.storyOffset.paragraphs[0]);var kt=kp.tables[-1];
    for(var r=0;r<o.rows.length;r++)for(var c=0;c<o.rows[r].length;c++)kt.rows[r].cells[c].contents=o.rows[r][c];}
  else if(o.op=='star'){var start=st.characters.length;var s='\r\u2605 '+o.label+' '+o.nums+'\r\r';st.insertionPoints[-1].contents=s;
    st.characters[start].paragraphs[0].applyParagraphStyle(TABLE,true);           // blank line after the key table (as Ch1)
    var p1=st.characters[start+1].paragraphs[0];p1.applyParagraphStyle(TABLE,true); // star line; GREP style sets the star in Segoe UI Symbol
    var p2=st.characters[st.characters.length-1].paragraphs[0];p2.applyParagraphStyle(TABLE,true);
    p1.characters.itemByRange(1,1+o.label.length).fontStyle='Bold';}
}
flush();
var added=ensureFlow(); log('pages added for text: '+added+'  ('+((new Date().getTime()-t0)/1000)+'s)');

// ---------- layout passes (need composed text) ----------
doc.recompose();
function relX(ip){ // horizontal position inside its frame; re-flows first if the text is overset
  for(var a=0;a<3;a++){try{var tf=ip.parentTextFrames[0];if(tf&&tf.isValid)return ip.horizontalOffset-tf.geometricBounds[1];}catch(e){} ensureFlow();}
  throw Error('cannot measure position');}
function nLines(p){for(var a=0;a<3;a++){try{if(p.parentTextFrames.length)return p.lines.length;}catch(e){} ensureFlow();}return p.lines.length;}
function paraAt(off){return st.characters[off].paragraphs[0];}
// group paragraphs
var groups={},order=[];
for(i=0;i<PARAS.length;i++){var g=PARAS[i].op.g;if(!g)continue;if(!groups[g]){groups[g]=[];order.push(g);}groups[g].push(PARAS[i]);}
var stat={paired:0,pairedItems:0,indent1:0,matchWide:0,matchOverflow:0};
// match lists: choose tab set
for(i=0;i<order.length;i++){var g=order[i];if(g.charAt(0)!='m')continue;var G=groups[g],mx=0;
  for(var j=0;j<G.length;j++){var p=paraAt(G[j].off);var s=p.contents;var tabs=[];for(var k=0;k<s.length;k++)if(s.charAt(k)=='\t')tabs.push(k);
    var probe=G[j].op.k=='matchrow'?tabs[2]:tabs[1]; if(probe===undefined)continue; var x=relX(p.insertionPoints[probe]); if(x>mx)mx=x;}
  if(mx>198){stat.matchWide++;for(j=0;j<G.length;j++){var p=paraAt(G[j].off);p.tabStops.everyItem().remove();
      p.tabStops.add({position:42,alignment:TabStopAlignment.LEFT_ALIGN});p.tabStops.add({position:240,alignment:TabStopAlignment.LEFT_ALIGN});p.tabStops.add({position:258,alignment:TabStopAlignment.LEFT_ALIGN});}
    if(mx>234){stat.matchOverflow++;log('match list wider than column: Q'+groups[g][0].op.q);}}}
doc.recompose();
// options / items: pair two per line when they fit, else Indent-1 for wrapping options
function fitsPair(G){if(G.length!=4&&G.length!=2)return false;
  for(var j=0;j<G.length;j++){var p=paraAt(G[j].off);if(nLines(p)!=1)return false;var x=relX(p.insertionPoints[-2]);if(j%2==0&&x>198)return false;if(j%2==1&&x>216)return false;}
  return true;}
var merges=[];
for(i=0;i<order.length;i++){var g=order[i],G=groups[g],c=g.charAt(0);
  if(c=='o'){ if(G[0].op.ar){for(var j=0;j<G.length;j++){paraAt(G[j].off).applyParagraphStyle(INDENT1,false);stat.indent1++;}continue;}
    if(fitsPair(G)){merges.push(G[0].off+G[0].op.t.length);if(G.length==4)merges.push(G[2].off+G[2].op.t.length);stat.paired++;}
    else{for(var j=0;j<G.length;j++){var p=paraAt(G[j].off);if(nLines(p)>1){p.applyParagraphStyle(INDENT1,false);stat.indent1++;}}}}
  else if(c=='i'){ if(fitsPair(G)){merges.push(G[0].off+G[0].op.t.length);if(G.length==4)merges.push(G[2].off+G[2].op.t.length);stat.pairedItems++;}}}
merges.sort(function(a,b){return b-a;});
for(i=0;i<merges.length;i++){var ch=st.characters[merges[i]];if(ch.contents=='\r')ch.remove();else log('merge skipped at '+merges[i]+' found '+ch.contents);}
doc.recompose();
// fit section-heading boxes to their text (Chapter 1 boxes hug the text)
for(i=0;i<topicTables.length;i++){var tb=st.tables.itemByID(topicTables[i]);if(!tb.isValid){log('topic box not found '+topicTables[i]);continue;}
  tb.columns[0].width=396;st.recompose();var cell=tb.cells[0];
  var nl=0;for(var a=0;a<3;a++){try{nl=cell.lines.length;var tx=cell.texts[0];var w=tx.insertionPoints[-1].horizontalOffset-tx.insertionPoints[0].horizontalOffset;break;}catch(e){ensureFlow();}}
  if(nl==1)tb.columns[0].width=Math.min(396,Math.ceil(w+8+24));}
added=ensureFlow();
// trim empty trailing frames/pages
st.recompose();
var trimmed=0;while(true){var lf=lastFrame();if(lf.characters.length>0)break;var pg=lf.parentPage;lf.remove();if(pg.allPageItems.length==0||pg.appliedMaster==AMASTER){if(pg.textFrames.length==0)pg.remove();}trimmed++;if(trimmed>50)break;}
log('stats '+stat.toSource()+' trimmed '+trimmed+' pages now '+doc.pages.length+' last page '+lastFrame().parentPage.name+' overset='+st.overflows);
log('chapter start char '+chapStartChar+' time '+((new Date().getTime()-t0)/1000)+'s');
var rf=File(REPORT);rf.encoding='UTF-8';rf.open('w');rf.write(LOG.join('\n'));rf.close();
}
try{MAIN();doc.textPreferences.typographersQuotes=TQ;}catch(e){doc.textPreferences.typographersQuotes=TQ;LOG.push('FATAL line '+e.line+': '+e);var rf=File(REPORT);rf.encoding='UTF-8';rf.open('w');rf.write(LOG.join('\n'));rf.close();}
LOG.join('\n');
