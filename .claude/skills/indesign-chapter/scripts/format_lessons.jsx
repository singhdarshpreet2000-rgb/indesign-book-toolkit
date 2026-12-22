// format_lessons.jsx  args:[firstLesson,lastLesson]  Formats lessons of the threaded story in Lesson 1's house style.
// Works on the OPEN document (must be the output/ working copy). Word-for-word check built in. ES3 / CS6 compatible.
// Order: (1) forced line breaks -> paragraph returns  (2) classify  (3) apply styles, delete blanks, add page-break blank  (4) tables, captions, figures  (5) verify
try{
var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;var lo=parseInt(arguments[0]||2,10),hi=parseInt(arguments[1]||25,10);
var log=[];var st=null,mx=0,i,k;
for(i=0;i<doc.stories.length;i++){if(doc.stories[i].paragraphs.length>mx){mx=doc.stories[i].paragraphs.length;st=doc.stories[i];}}
doc.textPreferences.smartTextReflow=false;
function norm(s){return s.replace(/[\s\u0016\uFFFC\u00A0\u2028\u2029\u0003]/g,'').replace(/\u2022/g,'o');}
var before=norm(st.contents);
function sig(){var o=[];for(var z=0;z<88;z++){var pz=st.paragraphs[z];var rr=pz.textStyleRanges;var t=pz.appliedParagraphStyle.name;for(var y=0;y<rr.length&&y<8;y++){t+='|'+rr[y].fontStyle+rr[y].pointSize;}o.push(t);}return o.join('\n');}
var sig1=sig();
function trim(s){return s.replace(/^[\s\u00A0]+|[\s\u00A0]+$/g,'');}
function ps(n){var s=doc.paragraphStyles.itemByName(n);if(!s.isValid)throw new Error('missing style '+n);return s;}
// caption style
var cap=doc.paragraphStyles.itemByName('Caption');
if(!cap.isValid){cap=doc.paragraphStyles.add({name:'Caption',basedOn:ps('Body Text')});cap.fontStyle='Bold';cap.pointSize=10;cap.justification=Justification.CENTER_ALIGN;cap.spaceBefore=6;cap.spaceAfter=4;log.push('created style Caption');}
ps('Subhead-1').keepLinesTogether=true;ps('Subhead-2').keepLinesTogether=true;ps('Subhead-1').keepWithNext=1;ps('Subhead-2').keepWithNext=1;ps('Chapter no').keepWithNext=1;ps('Chapter head').keepWithNext=1;
// ---- (1) forced line breaks
var nlf=0;
for(i=st.paragraphs.length-1;i>=0;i--){var raw=st.paragraphs[i].contents;if(raw.indexOf('\n')<0)continue;var pp=st.paragraphs[i];
 for(k=raw.length-1;k>=0;k--){if(raw.charAt(k)==='\n'){var ch=pp.characters[k];if(k>=raw.length-2){ch.remove();}else{ch.contents='\r';}nlf++;}}}
log.push('line breaks fixed: '+nlf);
// ---- (2) classify
var n=st.paragraphs.length,cls=[],les=[],lesson=0,sec=0,expectTitle=false,afterPre=false,inList=false;
function allBold(p){var r=p.textStyleRanges;for(var q=0;q<r.length;q++){if(trim(r[q].contents)==='')continue;if(String(r[q].fontStyle).toLowerCase().indexOf('bold')<0)return false;}return true;}
for(i=0;i<n;i++){var p=st.paragraphs[i];var rw=p.contents;var t=trim(rw.replace(/[\r\n]/g,' ').replace(/\u0016/g,'').replace(/\uFFFC/g,''));var c='';
 var m=/^Lesson Plan\s+(\d+)/.exec(t);
 if(m){lesson=parseInt(m[1],10);sec=0;expectTitle=true;afterPre=false;inList=false;c='Chapter no';}
 else if(rw.indexOf('\u0016')>=0){c='TABLE';}
 else if(rw.indexOf('\uFFFC')>=0){c='FIGURE';}
 else if(t===''){c='BLANK';}
 else if(expectTitle){c='Chapter head';expectTitle=false;}
 else if(/^(Preamble|References|Conclusion|Objectives?|Introduction)$/i.test(t)){c='Subhead-1';afterPre=/^Preamble$/i.test(t);inList=false;}
 else if(/^Keywords?:/i.test(t)){c='Keywords';afterPre=false;}
 else if(/^\d+\.[ ]+[A-Z]/.test(t)&&t.length<=110&&!/[.;]$/.test(t)&&parseInt(t,10)===sec+1&&!/^\d+\.\d/.test(t)){sec++;c='Subhead-1';inList=false;afterPre=false;}
 else if(/^\d+\.[ ]+[A-Z]/.test(t)&&rw.charAt(t.indexOf('.')+1)!=='\t'&&t.length<=100&&!/[.;:,]$/.test(t)&&!/^\d+\.\d/.test(t)&&parseInt(t,10)<=sec+1){if(parseInt(t,10)===sec+1)sec++;c='Subhead-1';inList=false;afterPre=false;}
 else if(/^\d+\.\d+\.?\s/.test(t)&&t.length<=120){c='Subhead-2';inList=false;afterPre=false;}
 else if(/^(Table|Figure|Fig\.)\s*\d+/i.test(t)&&t.length<200){c='CAPTION';}
 else if(/^[\t ]*(o|\u2022)[\t ]/.test(rw)){if(inList){c='Indent-1';}else{c='BULLET';}}
 else if(/^\d+\.[\t ]/.test(rw)){c='Indent';inList=true;afterPre=false;}
 else if(/^(Answer|Ans)\s*:/i.test(t)){c='Indent';}
 else if(afterPre&&t.length>200){c='PREAMBLE';afterPre=false;}
 else{c='Body Text';inList=false;}
 cls[i]=c;les[i]=lesson;}
// blanks before an opener belong to that opener's lesson
var nextOpen=0;for(i=n-1;i>=0;i--){if(cls[i]==='Chapter no'){nextOpen=les[i];}else if(cls[i]==='BLANK'&&nextOpen){les[i]=nextOpen;}else{nextOpen=0;}}
// ---- (3) apply, backward
var STYLE={'Chapter no':'Chapter no','Chapter head':'Chapter head','Subhead-1':'Subhead-1','Subhead-2':'Subhead-2','Body Text':'Body Text','Keywords':'Body Text','PREAMBLE':'Body Text','Indent':'Indent','Indent-1':'Indent-1','BULLET':'Indent','CAPTION':'Caption'};
var HEAD={'Chapter no':1,'Chapter head':1,'Subhead-1':1,'Subhead-2':1};
var cnt={del:0,ins:0,styled:0,glyph:0,tab:0,sh2:0};
function bulletChar(p,wantTab){var t=p.contents;var j=t.search(/[^\t ]/);if(j<0)return;var g=p.characters[j];
 if(t.charAt(j)==='\u2022'){g.contents='o';g=p.characters[j];cnt.glyph++;}
 try{g.appliedFont='Courier New';g.fontStyle='Regular';}catch(e){}g.pointSize=10;
 if(j>0)p.characters.itemByRange(0,j-1).remove();
 if(wantTab){p.insertionPoints[0].contents='\t';cnt.tab++;}}
function prevCls(i){for(var z=i-1;z>=0;z--){if(cls[z]!=='BLANK')return cls[z];}return '';}
function fixRuns(p,size,bold){var r=p.textStyleRanges,spec=[],q,tl=p.characters.length;if(tl===0)return;
 var pS=p.characters[0].index,pE=pS+tl-1,sto=p.parentStory;try{if(p.parent&&p.parent.constructor.name==='Cell')sto=p.parent;}catch(e){}
 for(q=0;q<r.length;q++){var rr=r[q];var fam='';try{fam=rr.appliedFont.fontFamily;}catch(e){}
  var a=rr.characters[0].index,b=a+rr.characters.length-1;if(a<pS)a=pS;if(b>pE)b=pE;if(b<a)continue;
  spec.push({a:a,b:b,fam:fam,fs:String(rr.fontStyle),sz:rr.pointSize});}
 for(q=spec.length-1;q>=0;q--){var x=spec[q];
  if(x.fam==='Courier New'&&bold!==true&&bold!==2){if(x.sz!==10)sto.characters.itemByRange(x.a,x.b).pointSize=10;continue;}
  var low=x.fs.toLowerCase();var it=low.indexOf('italic')>=0,bd=low.indexOf('bold')>=0;
  var fam2=(bold===2)?'Bodoni MT':'Times New Roman';
  var want='Regular';var wb=(bold===true||bold===2||bd),wi=it;if(wb&&wi){want='Bold Italic';}else if(wb){want='Bold';}else if(wi){want='Italic';}
  if(x.fam===fam2&&x.fs===want&&x.sz===size)continue;
  var seg=sto.characters.itemByRange(x.a,x.b);
  if(x.fam!==fam2){try{seg.appliedFont=fam2;}catch(e){}}
  try{seg.fontStyle=want;}catch(e){}
  if(x.sz!==size)seg.pointSize=size;}}
for(i=n-1;i>=0;i--){var L=les[i];if(L<lo||L>hi)continue;var c2=cls[i];var p2=st.paragraphs[i];
 if(c2==='BLANK'){
   var nextIsOpen=(i+1<n&&cls[i+1]==='Chapter no');
   var prevBlank=(i>0&&cls[i-1]==='BLANK'&&les[i-1]===L);
   if(nextIsOpen&&L>=2){p2.applyParagraphStyle(ps('Body Text'),false);p2.clearOverrides(OverrideType.PARAGRAPH_ONLY);p2.startParagraph=StartParagraph.NEXT_PAGE;if(p2.characters.length>1){p2.characters.itemByRange(0,p2.characters.length-2).remove();}continue;}
   if(i===0)continue;
   p2.remove();cnt.del++;continue;}
 if(c2==='TABLE'||c2==='FIGURE'){
   if(c2==='FIGURE'){p2.justification=Justification.CENTER_ALIGN;p2.spaceBefore=4;p2.spaceAfter=2;p2.keepWithNext=1;p2.firstLineIndent=0;p2.leftIndent=0;}
   continue;}
 var sn=STYLE[c2];if(!sn)continue;
 p2.applyParagraphStyle(ps(sn),false);p2.clearOverrides(OverrideType.PARAGRAPH_ONLY);
 var sty=ps(sn);
 if(c2==='BULLET'||(c2==='Indent-1'&&/^[\t ]*(o|\u2022)[\t ]/.test(p2.contents))){bulletChar(p2,c2==='Indent-1');}
 if(c2==='Chapter head'){fixRuns(p2,20,2);}
 else if(c2==='Chapter no'){fixRuns(p2,14,true);}
 else if(c2==='Subhead-1'){fixRuns(p2,12,true);p2.leading=14;}
 else if(c2==='Subhead-2'){fixRuns(p2,11,true);p2.leading=14;if(prevCls(i)==='Subhead-1'){p2.spaceBefore=0;cnt.sh2++;}}
 else if(c2==='CAPTION'){fixRuns(p2,10,true);p2.leading=12;if(/^Table/i.test(trim(p2.contents)))p2.keepWithNext=1;}
 else if(c2==='PREAMBLE'){fixRuns(p2,10,false);p2.leading=14;}
 else{fixRuns(p2,11,false);p2.leading=14;}
 if(p2.fillColor.name!=='Black')p2.fillColor=doc.swatches.itemByName('Black');
 cnt.styled++;
 if(c2==='Chapter no'&&L>=2){var prevP=(i>0)?cls[i-1]:'';
   if(prevP!=='BLANK'){p2.insertionPoints[0].contents='\r';var bl=st.paragraphs[i];bl.applyParagraphStyle(ps('Body Text'),false);bl.clearOverrides(OverrideType.ALL);bl.startParagraph=StartParagraph.NEXT_PAGE;cnt.ins++;
     var op=st.paragraphs[i+1];op.applyParagraphStyle(ps('Chapter no'),false);op.startParagraph=StartParagraph.ANY;}}
}
log.push('bullets: \u2022->o '+cnt.glyph+', leading tab added '+cnt.tab+'; Subhead-2 after Subhead-1 (sb 0): '+cnt.sh2);
log.push('styled='+cnt.styled+' deleted blanks='+cnt.del+' inserted page-break blanks='+cnt.ins);
// ---- (4) tables
var nt=0;
for(i=0;i<st.tables.length;i++){var tb=st.tables[i];
 var pgn='';var w=[];for(k=0;k<tb.columns.length;k++)w.push(tb.columns[k].width);
 var narrow=false;for(k=0;k<w.length;k++)if(w[k]<45)narrow=true;
 var sz=narrow?8:9.5,ins=narrow?2.5:4;
 var cells=tb.cells;
 for(k=0;k<cells.length;k++){var ce=cells[k];
  ce.topEdgeStrokeWeight=0.75;ce.bottomEdgeStrokeWeight=0.75;ce.leftEdgeStrokeWeight=0.75;ce.rightEdgeStrokeWeight=0.75;
  ce.topEdgeStrokeColor=doc.swatches.itemByName('Black');ce.bottomEdgeStrokeColor=doc.swatches.itemByName('Black');ce.leftEdgeStrokeColor=doc.swatches.itemByName('Black');ce.rightEdgeStrokeColor=doc.swatches.itemByName('Black');
  ce.topInset=ins;ce.bottomInset=ins;ce.leftInset=ins;ce.rightInset=ins;ce.fillColor=doc.swatches.itemByName('None');
  var cps=ce.paragraphs;for(var q=0;q<cps.length;q++){var cp=cps[q];cp.applyParagraphStyle(ps('Table'),false);cp.clearOverrides(OverrideType.PARAGRAPH_ONLY);
    fixRuns(cp,sz,ce.parentRow.index===0);cp.leading=sz+2.5;cp.justification=(ce.parentRow.index===0&&tb.columns.length>2)?Justification.CENTER_ALIGN:Justification.LEFT_ALIGN;cp.fillColor=doc.swatches.itemByName('Black');}}
 // fit to the text frame width (columns scaled proportionally), repeat header row
 try{var host=tb.storyOffset.parentTextFrames[0];var gb=host.geometricBounds,fw=gb[3]-gb[1],tw=0;for(k=0;k<tb.columns.length;k++)tw+=tb.columns[k].width;
  if(tw>fw-1){var sc=(fw-1)/tw;for(k=0;k<tb.columns.length;k++)tb.columns[k].width=tb.columns[k].width*sc;}
  if(tb.rows.length>1&&tb.headerRowCount===0)tb.headerRowCount=1;}catch(e){log.push('table fit err '+e.message);}
 // shrink until no overflow
 var guard=0;while(guard<6){var ov=false;for(k=0;k<cells.length;k++){if(cells[k].overflows){ov=true;break;}}if(!ov)break;sz-=0.5;if(sz<7)break;for(k=0;k<cells.length;k++){var cps2=cells[k].paragraphs;for(var q2=0;q2<cps2.length;q2++){cps2[q2].pointSize=sz;cps2[q2].leading=sz+2.5;}}guard++;}
 nt++;}
log.push('tables formatted: '+nt);
// ---- (5) verify
var after=norm(st.contents);
var sig2=sig();log.push('LESSON 1 FORMATTING UNCHANGED: '+(sig1===sig2?'PASS':'FAIL'));
log.push('WORD-FOR-WORD: '+(before===after?'PASS ('+after.length+' chars)':'FAIL before='+before.length+' after='+after.length));
log.push('overset: '+st.overflows+' pages='+doc.pages.length);
if(before===after&&sig1===sig2)doc.save(); else log.push("NOT SAVED - verification failed; close without saving");
log.join('\n')
}catch(e){'ERROR line '+e.line+': '+e.message}
