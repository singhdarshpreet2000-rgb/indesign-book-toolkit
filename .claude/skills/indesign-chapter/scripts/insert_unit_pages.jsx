// insert_unit_pages.jsx  Every lesson opens on a right-hand page; units II-V get their own page (unit banner on a right page, blank left page, lesson on the right),
// like Unit I / blank / Lesson 1. Pages are inserted EMPTY (no text frame) so the threaded story simply skips them. Page insertion is verified after every step
// (opener must move by exactly the number of pages inserted, inserted pages must be empty, the page before them must carry text) - the script stops otherwise.
// The unit banners are anchored inside the previous lesson's text, so each banner is duplicated onto its new page as a free frame and the anchored original removed.
// Lessons are processed in order; page sides are derived from the document offset (page 1 = right). ES3/CS6.
try{
var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;
var st=doc.stories.itemByID(8221);var log=[],i,k;
function norm(s){return s.replace(/[\s\u0016\uFFFC\u00A0\u2028\u2029\u0003]/g,'');}
var before=norm(st.contents);
var units={};
for(i=0;i<doc.stories.length;i++){var s=doc.stories[i];if(s.id!==8221&&s.paragraphs.length===3){var t=s.paragraphs[1].contents;var m=/^\s*Unit-(IV|V|III|II|I)/.exec(t);if(m)units[m[1]]=s.id;}}
var lessonUnit={6:'II',11:'III',16:'IV',21:'V'};
var opener={};
for(i=0;i<st.paragraphs.length;i++){var p=st.paragraphs[i];if(p.appliedParagraphStyle.name==='Chapter no'){var m2=/Lesson Plan\s+(\d+)/.exec(p.contents);if(m2)opener[parseInt(m2[1],10)]=p;}}
function off(L){var re=new RegExp('^[\\s\\u00A0]*Lesson Plan\\s+'+L+'\\b');for(var q=0;q<doc.pages.length;q++){var tf=doc.pages[q].textFrames;for(var w=0;w<tf.length;w++){if(tf[w].parentStory.id===8221&&re.test(tf[w].contents))return q;}}throw new Error('opener page of lesson '+L+' not found');}
function hasStory(pg){for(var q=0;q<pg.textFrames.length;q++){if(pg.textFrames[q].parentStory.id===8221)return true;}return false;}
var added=0;
for(var L=2;L<=25;L++){
 var o=off(L);var right=(o%2===0);var uk=lessonUnit[L];var n;
 if(uk){n=right?2:3;}else{n=right?0:1;}
 if(n===0)continue;
 if(!hasStory(doc.pages[o-1]))throw new Error('lesson '+L+': page before opener has no text');
 for(k=0;k<n;k++){var np=doc.pages.add(LocationOptions.AFTER,doc.pages[o-1+k]);try{np.appliedMaster=NothingEnum.NOTHING;}catch(e){}}
 added+=n;
 var o2=off(L);
 if(o2!==o+n)throw new Error('lesson '+L+': opener moved '+(o2-o)+' not '+n);
 for(k=0;k<n;k++){if(hasStory(doc.pages[o+k]))throw new Error('lesson '+L+': inserted page '+(o+k+1)+' is not empty');}
 if(!hasStory(doc.pages[o-1]))throw new Error('lesson '+L+': text page lost before inserted pages');
 if(off(L)%2!==0)throw new Error('lesson '+L+' opener not on right page');
 if(uk){
   var up=doc.pages[right?o:o+1];var pb=up.bounds;
   var src=doc.stories.itemByID(units[uk]).textContainers[0];
   var dup=src.duplicate(up);var y=pb[0]+295.8,x=pb[1]+72.4;
   dup.geometricBounds=[y,x,y+128.45,x+360];
   if(!dup.parentPage||dup.parentPage.name!==up.name)throw new Error('unit '+uk+' banner not on page '+up.name);
   src.remove();
   log.push('unit '+uk+' banner on page '+up.name+', lesson '+L+' opens on page '+doc.pages[off(L)].name);
 } else log.push('lesson '+L+' moved to right page '+doc.pages[off(L)].name);
}
var after=norm(st.contents);
log.push('pages added: '+added+' total='+doc.pages.length+' overflows='+st.overflows);
log.push('WORD-FOR-WORD: '+(before===after?'PASS':'FAIL'));
if(before===after)doc.save();
log.join('\n')
}catch(e){'ERROR line '+e.line+': '+e.message}
