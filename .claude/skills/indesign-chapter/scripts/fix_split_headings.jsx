// fix_split_headings.jsx  A numbered heading split over two paragraphs ("4.1. Leguminous Specimen " + "1: Crotalaria juncea ...")
// is joined back into ONE paragraph by removing the paragraph return between them (whitespace-only change).
// The joined paragraph keeps the heading's style and space-before; text becomes bold (italic runs -> bold italic).
// Lesson 1 never touched. Word-for-word verified; saves only on PASS. ES3/CS6.
try{
var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();
app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;
var st=null,mx=0,i;for(i=0;i<doc.stories.length;i++){if(doc.stories[i].paragraphs.length>mx){mx=doc.stories[i].paragraphs.length;st=doc.stories[i];}}
function norm(s){return s.replace(/[\s\u0016\uFFFC\u00A0\u2028\u2029\u0003]/g,'');}
function sig(){var o=[];for(var z=0;z<88;z++){var pz=st.paragraphs[z];var rr=pz.textStyleRanges;var t=pz.appliedParagraphStyle.name;for(var y=0;y<rr.length&&y<8;y++){t+='|'+rr[y].fontStyle+rr[y].pointSize;}o.push(t);}return o.join('\n');}
var before=norm(st.contents),sig1=sig(),log=[],n=0;
var c=st.paragraphs.everyItem().contents,L=0,hits=[];
for(i=0;i<c.length-1;i++){var t=String(c[i]);var m=/^Lesson Plan\s+(\d+)/.exec(t);if(m)L=parseInt(m[1],10);
 if(L<2)continue;
 if(/^\d+\.\d+\.?\s+\S/.test(t)&&t.length<80&&/[ \u00A0]\r$/.test(t)&&/^\d+\s*:\s/.test(String(c[i+1])))hits.push(i);}
for(var h=hits.length-1;h>=0;h--){var k=hits[h];var p=st.paragraphs[k];
 var sty=p.appliedParagraphStyle,sb=p.spaceBefore;
 p.characters[p.characters.length-1].remove();
 p=st.paragraphs[k];p.applyParagraphStyle(sty,false);p.clearOverrides(OverrideType.PARAGRAPH_ONLY);p.spaceBefore=sb;p.leading=14;
 var r=p.textStyleRanges,spec=[],pS=p.characters[0].index,pE=pS+p.characters.length-1,q;
 for(q=0;q<r.length;q++){var a=r[q].characters[0].index,b=a+r[q].characters.length-1;if(a<pS)a=pS;if(b>pE)b=pE;if(b<a)continue;spec.push({a:a,b:b,it:String(r[q].fontStyle).toLowerCase().indexOf('italic')>=0});}
 for(q=0;q<spec.length;q++){var seg=st.characters.itemByRange(spec[q].a,spec[q].b);seg.appliedFont='Times New Roman';seg.fontStyle=spec[q].it?'Bold Italic':'Bold';seg.pointSize=11;}
 n++;log.push('joined: '+p.contents.substr(0,70));}
var after=norm(st.contents),sig2=sig();
log.push('headings joined: '+n);
log.push('LESSON 1 FORMATTING UNCHANGED: '+(sig1===sig2?'PASS':'FAIL'));
log.push('WORD-FOR-WORD: '+(before===after?'PASS':'FAIL'));
if(before===after&&sig1===sig2){doc.save();log.push('saved');}else log.push('NOT SAVED - verification failed; close without saving');
log.join('\n')
}catch(e){'ERROR line '+e.line+': '+e.message}
