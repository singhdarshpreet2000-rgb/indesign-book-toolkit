// fix_headings.jsx  Pass 3 on an already formatted book: numbered headings that are still Body Text / Indent
// ("N. Title" typed with a space, or a heading paragraph that also holds a table anchor) become Subhead-1 / Subhead-2. Lesson 1 is never touched.
// Word-for-word verified; saves only on PASS. ES3/CS6.
try{
var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;
var st=doc.stories.itemByID(8221);var n=st.paragraphs.length,i,log=[];
function norm(s){return s.replace(/[\s\u0016\uFFFC\u00A0\u2028\u2029\u0003]/g,'');}
var before=norm(st.contents);
var start=0;for(i=1;i<n;i++){if(/^Lesson Plan\s+2\b/.test(st.paragraphs[i].contents)){start=i;break;}}
var s1=doc.paragraphStyles.itemByName('Subhead-1'),s2=doc.paragraphStyles.itemByName('Subhead-2');var cnt=0,ex=[];
for(i=n-1;i>=start;i--){var p=st.paragraphs[i];var sn=p.appliedParagraphStyle.name;if(sn!=='Body Text'&&sn!=='Indent')continue;
 var raw=p.contents;var hasAnchor=raw.indexOf('\u0016')>=0;var t=raw.replace(/[\r\n\u0016\uFFFC]/g,'').replace(/^[\s\u00A0]+|[\s\u00A0]+$/g,'');
 if(t.length===0||t.length>100||/[.;:,]$/.test(t))continue;
 var m=/^(\d+)(\.\d+)?\.?[ ]+[A-Z]/.exec(t);if(!m)continue;
 var tabAfter=/^\d+(\.\d+)?\.\t/.test(t);if(tabAfter)continue;
 var sub=!!m[2];
 if(!hasAnchor&&sn==='Body Text'&&!sub&&parseInt(m[1],10)>12)continue;
 p.applyParagraphStyle(sub?s2:s1,false);p.clearOverrides(OverrideType.PARAGRAPH_ONLY);
 try{p.fontStyle='Bold';}catch(e){}p.pointSize=sub?11:12;p.leading=14;
 cnt++;if(ex.length<12)ex.push(i+':'+t.substr(0,35));}
log.push('headings restyled: '+cnt+' '+ex.join(' | '));
var after=norm(st.contents);log.push('WORD-FOR-WORD: '+(before===after?'PASS':'FAIL'));
var t1=st.paragraphs[2];log.push('Lesson 1 title: '+t1.fontStyle+' '+t1.pointSize);
if(before===after)doc.save();
log.join('\n')}catch(e){'ERROR line '+e.line+': '+e.message}
