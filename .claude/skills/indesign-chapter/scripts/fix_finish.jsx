// fix_finish.jsx  Final pass on Lessons 2-25 (Lesson 1 never touched). Word-for-word verified; saves only on PASS. ES3/CS6.
// (1) tables: drop an all-empty first row, real header row repeats, space before/after 6 pt, table in its own Body Text paragraph
//     (a table anchored at the start of a heading/body paragraph inherited its indent and touched the text after it)
// (2) Subhead-2 directly after Subhead-1: space before 0; all Subhead-1/2: keep lines together + keep with next
// (3) 'Keywords:' line: label bold, list regular (Lesson 1)
try{
var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();
app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;
var st=doc.stories.itemByID(8221),log=[],i,k;
function norm(s){return s.replace(/[\s\u0016\uFFFC\u00A0\u2028\u2029\u0003]/g,'');}
function sig(){var o=[];for(var z=0;z<88;z++){var pz=st.paragraphs[z];var rr=pz.textStyleRanges;var t=pz.appliedParagraphStyle.name;for(var y=0;y<rr.length&&y<8;y++){t+='|'+rr[y].fontStyle+rr[y].pointSize;}o.push(t);}return o.join('\n');}
var before=norm(st.contents),sig1=sig();
var l2=-1;var cs=st.paragraphs.everyItem().contents;for(i=0;i<cs.length;i++){if(/^Lesson Plan\s+2\b/.test(cs[i])){l2=st.paragraphs[i].characters[0].index;break;}}
if(l2<0)throw new Error('Lesson Plan 2 not found');
var body=doc.paragraphStyles.itemByName('Body Text');
// (1) tables, backward
var nRow=0,nSplit=0,nT=0;
for(i=st.tables.length-1;i>=0;i--){var tb=st.tables[i];var a=tb.storyOffset.index;if(a<l2)continue;nT++;
 var r0='';for(k=0;k<tb.rows[0].cells.length;k++)r0+=tb.rows[0].cells[k].contents;
 if(r0.replace(/\s/g,'')===''&&tb.rows.length>2){tb.headerRowCount=0;tb.rows[0].remove();nRow++;}
 if(tb.rows.length>1)tb.headerRowCount=1;
 tb.spaceBefore=6;tb.spaceAfter=6;
 var ch=st.characters[a+1];if(ch.isValid&&ch.contents!=='\r'){st.insertionPoints[a+1].contents='\r';nSplit++;}
 if(a>0&&st.characters[a-1].contents!=='\r'){st.insertionPoints[a].contents='\r';nSplit++;a++;}
 var tp=st.characters[a].paragraphs[0];var nxt=st.characters[a+2].paragraphs[0];
 var nsty=tp.appliedParagraphStyle;nxt.applyParagraphStyle(nsty,false);
 tp.applyParagraphStyle(body,false);tp.clearOverrides(OverrideType.PARAGRAPH_ONLY);tp.leftIndent=0;tp.firstLineIndent=0;tp.justification=Justification.LEFT_ALIGN;tp.keepWithNext=0;}
log.push('tables: '+nT+', empty first rows removed '+nRow+', table paragraphs split out '+nSplit);
// (2)+(3) paragraphs
var ps=st.paragraphs,n=ps.length,prev='',nSb=0,nKw=0,inL=false;
var names=ps.everyItem().appliedParagraphStyle,cont=ps.everyItem().contents;
for(i=0;i<n;i++){if(!inL){if(/^Lesson Plan\s+2\b/.test(cont[i]))inL=true;else continue;}
 var nm=names[i].name,t=String(cont[i]);if(t.replace(/[\s\u00A0]/g,'')==='')continue;
 if(nm==='Subhead-1'||nm==='Subhead-2'){var p=ps[i];p.keepLinesTogether=true;p.keepWithNext=1;
   if(nm==='Subhead-2'&&prev==='Subhead-1'&&p.spaceBefore!==0){p.spaceBefore=0;nSb++;}}
 if(/^Keywords?\s*:/i.test(t)){var p2=ps[i];var c=t.indexOf(':');var len=p2.characters.length;
   var lab=p2.characters.itemByRange(0,c);lab.appliedFont='Times New Roman';lab.fontStyle='Bold';lab.pointSize=11;
   if(len-2>c){var rest=p2.characters.itemByRange(c+1,len-1);rest.appliedFont='Times New Roman';rest.fontStyle='Regular';rest.pointSize=11;}nKw++;}
 prev=nm;}
log.push('Subhead-2 after Subhead-1 set to sb 0: '+nSb+'; Keywords lines normalised: '+nKw);
var after=norm(st.contents),sig2=sig();
log.push('LESSON 1 FORMATTING UNCHANGED: '+(sig1===sig2?'PASS':'FAIL'));
log.push('WORD-FOR-WORD: '+(before===after?'PASS':'FAIL'));
if(before===after&&sig1===sig2){doc.save();log.push('saved');}else log.push('NOT SAVED - verification failed; close without saving');
log.join('\n')
}catch(e){'ERROR line '+e.line+': '+e.message}
