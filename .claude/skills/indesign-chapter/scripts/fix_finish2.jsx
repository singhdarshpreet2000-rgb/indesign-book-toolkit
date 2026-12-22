// fix_finish2.jsx  args:[dry|apply]  Second final pass on Lessons 2-25 from lesson-qa (Lesson 1 never touched). Word-for-word verified.
// (1) short unstyled heading lines (Step/Phase/Part N:, subtitle lines, 'Procedural Demonstration' ...) -> bold run-in heading (Body Text, Lesson 1 'Summative Short Questions')
// (2) numbered sub-items typed as Subhead-1 under another section (decisions list SUB) -> Subhead-2
// (3) Subhead-2 space before: 0 after Subhead-1, else 12
// (4) duplicate blank before the page-break blank -> deleted; page-break blanks -> NEXT_ODD_PAGE
// (5) Indent-1 lead-in up to ':' (<50 chars, regular) -> italic
try{
var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();
app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;var dry=(arguments[0]!=='apply');
var st=doc.stories.itemByID(8221),log=[],i,k;
function norm(s){return s.replace(/[\s\u0016\uFFFC\u00A0\u2028\u2029\u0003]/g,'').replace(/\u2022/g,'o');}
function sig(){var o=[];for(var z=0;z<88;z++){var pz=st.paragraphs[z];var rr=pz.textStyleRanges;var t=pz.appliedParagraphStyle.name;for(var y=0;y<rr.length&&y<8;y++){t+='|'+rr[y].fontStyle+rr[y].pointSize;}o.push(t);}return o.join('\n');}
function trim(s){return s.replace(/^[\s\u00A0]+|[\s\u00A0]+$/g,'');}
var before=norm(st.contents),sig1=sig();
var SUB=[/^1\.\s*Preparation of the Jaggery Slurry/i,/^2\.\s*Seed Coating Procedure/i,/^3\.\s*Air-Drying and Sowing/i,/^1\.\s*Sesbania aculeata \(Dhaincha\) Dynamics/i,/^2\.\s*Crotalaria juncea \(Sunnhemp\) Dynamics/i,/^1\.\s*Total Cost/i,/^2\.\s*Nutrient Equivalence/i,/^3\.\s*Net Economic Benefit/i];
var ps=st.paragraphs,n=ps.length;var names=ps.everyItem().appliedParagraphStyle,cont=ps.everyItem().contents;
var first=-1;for(i=0;i<n;i++){if(/^Lesson Plan\s+2\b/.test(cont[i])){first=i;break;}}
var s2=doc.paragraphStyles.itemByName('Subhead-2');
var bold=[],sub=[],dels=[],nOdd=0,nIt=0,L=2;
function isBlank(t){return trim(String(t).replace(/\r/g,''))==='';}
function runsPlain(p){var r=p.textStyleRanges;for(var q=0;q<r.length;q++){var fs=String(r[q].fontStyle).toLowerCase();if(fs.indexOf('bold')>=0&&trim(r[q].contents)!=='')return false;}return true;}
for(i=first;i<n;i++){var t=String(cont[i]),nm=names[i].name,tt=trim(t.replace(/\r/g,''));var m=/^Lesson Plan\s+(\d+)/.exec(tt);if(m)L=parseInt(m[1],10);
 if(nm==='Subhead-1'){for(k=0;k<SUB.length;k++){if(SUB[k].test(tt)){sub.push(i);break;}}}
 if(isBlank(t)&&i+1<n&&isBlank(cont[i+1])&&i+2<n&&/^Lesson Plan/.test(cont[i+2]))dels.push(i);
 if(nm!=='Body Text'||tt===''||/[\u0016\uFFFC=\\]/.test(t))continue;
 var words=tt.split(/\s+/).length;
 if(tt.length>90||words>12||/[.,;:?!]$/.test(tt)||!/^[A-Z]/.test(tt)||/^Keywords?/i.test(tt)||/^(Table|Figure|Fig\.)\s*\d/i.test(tt))continue;
 var nx=i+1;while(nx<n&&isBlank(cont[nx]))nx++;if(nx>=n)continue;
 if(!runsPlain(ps[i]))continue;
 bold.push(i);log.push('  bold L'+L+' #'+i+': '+tt);}
log.unshift('candidates: bold run-in headings '+bold.length+', Subhead-1 -> Subhead-2 '+sub.length+', duplicate blanks '+dels.length);
for(k=0;k<sub.length;k++)log.push('  sub L? #'+sub[k]+': '+trim(String(cont[sub[k]])).substr(0,60));
if(dry){log.join('\n');}else{
 // apply (no paragraph count change until deletions, done last and backward)
 for(k=0;k<bold.length;k++){var p=ps[bold[k]];var r=p.textStyleRanges,spec=[],pS=p.characters[0].index,pE=pS+p.characters.length-1,q;
  for(q=0;q<r.length;q++){var a=r[q].characters[0].index,b=a+r[q].characters.length-1;if(a<pS)a=pS;if(b>pE)b=pE;if(b<a)continue;spec.push({a:a,b:b,it:String(r[q].fontStyle).toLowerCase().indexOf('italic')>=0});}
  for(q=0;q<spec.length;q++){var seg=st.characters.itemByRange(spec[q].a,spec[q].b);seg.fontStyle=spec[q].it?'Bold Italic':'Bold';}
  p.keepWithNext=1;}
 for(k=0;k<sub.length;k++){var ph=ps[sub[k]];ph.applyParagraphStyle(s2,false);ph.clearOverrides(OverrideType.PARAGRAPH_ONLY);ph.leading=14;ph.keepLinesTogether=true;ph.keepWithNext=1;
  var rs=ph.characters.itemByRange(0,ph.characters.length-1);rs.pointSize=11;}
 // (3) Subhead-2 space before, (4b) odd page, (5) Indent-1 lead-ins
 names=ps.everyItem().appliedParagraphStyle;var prev='',nSb=0;
 for(i=first;i<n;i++){var nm2=names[i].name,t2=String(cont[i]);if(isBlank(t2)){if(i+1<n&&/^Lesson Plan/.test(cont[i+1])){ps[i].startParagraph=StartParagraph.NEXT_ODD_PAGE;nOdd++;}continue;}
  if(nm2==='Subhead-2'){var want=(prev==='Subhead-1')?0:12;if(ps[i].spaceBefore!==want){ps[i].spaceBefore=want;nSb++;}}
  if(nm2==='Indent-1'){var pi=ps[i];var mm=/^\t?o\t([^:\r]{1,50}):/.exec(t2);if(mm){var a0=t2.indexOf('o\t')+2,a1=a0+mm[1].length;var lead=pi.characters.itemByRange(a0,a1);var fs0=String(pi.characters[a0].fontStyle);if(fs0==='Regular'){lead.fontStyle='Italic';nIt++;}}}
  prev=nm2;}
 for(k=dels.length-1;k>=0;k--){ps[dels[k]].remove();}
 log.push('applied: bold '+bold.length+', sub '+sub.length+', Subhead-2 sb fixed '+nSb+', NEXT_ODD_PAGE '+nOdd+', Indent-1 italic lead-ins '+nIt+', blanks deleted '+dels.length);
 var after=norm(st.contents),sig2=sig();
 log.push('LESSON 1 FORMATTING UNCHANGED: '+(sig1===sig2?'PASS':'FAIL'));log.push('WORD-FOR-WORD: '+(before===after?'PASS':'FAIL'));
 if(before===after&&sig1===sig2){doc.save();log.push('saved');}else log.push('NOT SAVED - verification failed; close without saving');
 log.join('\n');}
}catch(e){'ERROR line '+e.line+': '+e.message}
