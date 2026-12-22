// check_layout.jsx  args: [docName]  -> layout checks for the MCQ book, one line per check (PASS/FAIL/INFO)
var doc=app.documents.itemByName(arguments[0]); var o=[]; var bad=0;
function R(ok,msg){o.push((ok?'PASS ':'FAIL ')+msg);if(!ok)bad++;}
function mainStory(doc){var s=null,mx=-1;for(var z=0;z<doc.stories.length;z++){var L=doc.stories[z].characters.length;if(L>mx){mx=L;s=doc.stories[z];}}return s;} // longest story = the threaded chapter text
var st=mainStory(doc); st.recompose();
R(!st.overflows,'main story not overset');
var P=st.paragraphs,sty=P.everyItem().appliedParagraphStyle,con=P.everyItem().contents,opens=[],TA=String.fromCharCode(22);
for(var i=0;i<P.length;i++){if(sty[i].name=='Chapter no'){var pg=P[i].parentTextFrames[0].parentPage;var t=P[i].tables.length?String(P[i].tables[0].cells[0].contents):'';opens.push({t:t,pg:pg});}}
for(i=0;i<opens.length;i++){var pg=opens[i].pg;R(pg.side==PageSideOptions.RIGHT_HAND&&!pg.appliedMaster,opens[i].t+' opens on right-hand page '+pg.name+' without running head');}
// pages: every page with A-Master holds body text; blank/opener/part pages have no master
var emptyBody=0,orphanA=[];for(i=0;i<doc.pages.length;i++){var p=doc.pages[i];if(p.appliedMaster&&p.textFrames.length==0)orphanA.push(p.name);if(p.appliedMaster&&p.textFrames.length&&p.textFrames[0].characters.length==0)emptyBody++;}
R(orphanA.length==0,'no running-head page without text ('+orphanA.join(',')+')'); R(emptyBody==0,'no empty body frames ('+emptyBody+')');
// fonts
var f=doc.fonts,miss=[],nir=[];for(i=0;i<f.length;i++){var x=f[i];if(x.status!=FontStatus.INSTALLED)miss.push(x.name.replace('\t',' '));if(x.name.indexOf('Nirmala')==0){var loc='';try{loc=x.location;}catch(e){}nir.push(x.name.replace('\t',' ')+' <- '+loc.split('/').pop());}}
o.push('INFO Nirmala in use: '+nir.join('; '));
R(miss.length==0,'all fonts available'+(miss.length?' - missing: '+miss.join(', '):''));
o.push('INFO pages='+doc.pages.length+' chapters='+opens.length);
o.push(bad?'RESULT FAIL ('+bad+')':'RESULT PASS');
o.join('\n');
