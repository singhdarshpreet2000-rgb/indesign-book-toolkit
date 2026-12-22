// classify_lessons.jsx  args:[firstLesson,lastLesson]  READ-ONLY dry run.
// Classifies every paragraph of the lesson story into Lesson 1's house styles. Prints TSV: idx, lesson, class, flag, text.
// ES3 / InDesign CS6 compatible. Does not modify the document.
try{
var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();var st=null,mx=0,i;
for(i=0;i<doc.stories.length;i++){if(doc.stories[i].paragraphs.length>mx){mx=doc.stories[i].paragraphs.length;st=doc.stories[i];}}
var lo=parseInt(arguments[0]||1,10),hi=parseInt(arguments[1]||99,10);
var out=[],lesson=0,sec=0,prev='',expectTitle=false,afterPreamble=false,inList=false,n=st.paragraphs.length;
function trim(s){return s.replace(/^[\s\u00A0]+|[\s\u00A0]+$/g,'');}
function allBold(p){var r=p.textStyleRanges;for(var k=0;k<r.length;k++){if(trim(r[k].contents)==='')continue;if(String(r[k].fontStyle).toLowerCase().indexOf('bold')<0)return false;}return true;}
for(i=0;i<n;i++){
 var p=st.paragraphs[i];var raw=p.contents;var t=trim(raw.replace(/[\r\n]/g,' ').replace(/\u0016/g,'').replace(/\uFFFC/g,''));
 var cls='',flag='';
 var isTable=raw.indexOf('\u0016')>=0, isGraphic=raw.indexOf('\uFFFC')>=0;
 var m=/^Lesson Plan\s+(\d+)/.exec(t);
 if(m){lesson=parseInt(m[1],10);sec=0;expectTitle=true;afterPreamble=false;inList=false;cls='Chapter no';if(t.length>16&&!/^Lesson Plan\s+\d+$/.test(t))flag='LF-merged title?';}
 else if(isTable){cls='TABLE';}
 else if(isGraphic){cls='FIGURE';flag='figure';}
 else if(t===''){cls='BLANK';}
 else if(expectTitle){cls='Chapter head';expectTitle=false;if(t==='Preamble'){cls='Subhead-1';flag='no title found';}}
 else if(raw.replace(/\r$/,'').indexOf('\n')>=0&&raw.length>60){cls='SPLIT';flag='contains forced line break: '+raw.substr(0,30).replace(/\n/g,'<LF>');}
 else if(/^(Preamble|References|Conclusion|Objectives?|Introduction)$/i.test(t)){cls='Subhead-1';afterPreamble=/^Preamble$/i.test(t);inList=false;}
 else if(/^Keywords?:/i.test(t)){cls='Body Text';flag='keywords';afterPreamble=false;}
 else if(/^(\d+)\.\s*(\t|\s)\s*[A-Z]/.test(t)&&t.length<=110&&!/[.;]$/.test(t)&&parseInt(t,10)===sec+1&&!/^\d+\.\d/.test(t)){sec++;cls='Subhead-1';inList=false;afterPreamble=false;}
 else if(/^\d+\.\d+\.?\s/.test(t)&&t.length<=120&&!/\.$/.test(t)){cls='Subhead-2';inList=false;afterPreamble=false;}
 else if(/^\d+\.\d+\.?\s/.test(t)&&t.length<=120){cls='Subhead-2';flag='ends with period';afterPreamble=false;}
 else if(/^(Table|Figure|Fig\.)\s*\d+/i.test(t)&&t.length<200){cls='CAPTION';flag='caption style not defined by Lesson 1';}
 else if(/^[\t ]*(o|\u2022)[\t ]/.test(raw)||/^\u2022/.test(raw)){cls=(/^\u2022/.test(raw)&&!inList)?'BULLET-L1':'Indent-1';if(cls==='BULLET-L1')flag='top-level bullet: no Lesson 1 equivalent';}
 else if(/^\d+\.\t/.test(raw)||/^\d+\.\s/.test(t)){cls='Indent';inList=true;afterPreamble=false;}
 else if(/^(Answer|Ans)\s*:/i.test(t)){cls='Indent';flag='answer line';}
 else if(afterPreamble&&t.length>200){cls='Body Text';flag='preamble(10pt)';afterPreamble=false;}
 else{cls='Body Text';if(t.length<90&&allBold(p)){flag='short bold line';}if(inList&&t.length>0)inList=false;}
 if(lesson>=lo&&lesson<=hi||(m&&lesson>=lo&&lesson<=hi))out.push(i+'\t'+lesson+'\t'+cls+'\t'+flag+'\t'+t.substr(0,70));
 else if(lesson===0&&lo<=1)out.push(i+'\t0\t'+cls+'\t'+flag+'\t'+t.substr(0,70));
}
out.join('\n')
}catch(e){'ERROR line '+e.line+': '+e.message}
