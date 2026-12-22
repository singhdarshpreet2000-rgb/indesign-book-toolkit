// fix_tables_units.jsx  gives the unit banner paragraphs their own styles so they no longer feed the 'Running Header' text variable (which reads style 'Chapter head'). ES3/CS6.
try{
var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;
var st=doc.stories.itemByID(8221);var log=[],i,k,q;
// unit banner styles
var ch=doc.paragraphStyles.itemByName('Chapter head');
var ut=doc.paragraphStyles.itemByName('Unit title');if(!ut.isValid){ut=doc.paragraphStyles.add({name:'Unit title',basedOn:ch});}
var us=doc.paragraphStyles.itemByName('Unit subtitle');if(!us.isValid){us=doc.paragraphStyles.add({name:'Unit subtitle',basedOn:ch});}
var n=0;
for(i=0;i<doc.stories.length;i++){var s=doc.stories[i];if(s.id===8221||s.paragraphs.length!==3)continue;
 if(!/^\s*Unit-/.test(s.paragraphs[1].contents))continue;
 s.paragraphs[1].applyParagraphStyle(ut,false);s.paragraphs[2].applyParagraphStyle(us,false);n++;}
log.push('unit banners restyled: '+n);
doc.save();
log.join('\n')
}catch(e){'ERROR line '+e.line+': '+e.message}
