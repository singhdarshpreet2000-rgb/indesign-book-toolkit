// fix_unit_styles.jsx  Unit title / Unit subtitle styles carry the ORIGINAL banner look (title Bodoni Bold 20, sa 3 pt; subtitle Times Italic 11, sa 12 pt),
// banner frames return to the original 128.45 x 360 pt size (centred), then grow only if text still overflows. ES3/CS6.
try{var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;var log=[];
var ut=doc.paragraphStyles.itemByName('Unit title'),us=doc.paragraphStyles.itemByName('Unit subtitle');
ut.spaceBefore=0;ut.spaceAfter=3;
us.appliedFont='Times New Roman';us.fontStyle='Italic';us.pointSize=11;us.spaceBefore=0;us.spaceAfter=12;us.leading=Leading.AUTO;
for(var i=0;i<doc.stories.length;i++){var s=doc.stories[i];if(s.id===8221||s.paragraphs.length!==3)continue;if(!/^\s*Unit-/.test(s.paragraphs[1].contents))continue;
 s.paragraphs[1].clearOverrides(OverrideType.PARAGRAPH_ONLY);s.paragraphs[2].clearOverrides(OverrideType.PARAGRAPH_ONLY);
 var f=s.textContainers[0];var gb=f.geometricBounds;var cy=(gb[0]+gb[2])/2;var h=128.45;f.geometricBounds=[cy-h/2,gb[1],cy+h/2,gb[3]];var n=0;
 while(f.overflows&&n<30){h+=14;f.geometricBounds=[cy-h/2,gb[1],cy+h/2,gb[3]];n++;}
 log.push(s.paragraphs[1].contents.substr(0,8).replace(/[\r\n]/g,'')+' page '+f.parentPage.name+' height '+Math.round(h)+' overflow='+f.overflows+' title sa='+s.paragraphs[1].spaceAfter+' sub '+s.paragraphs[2].fontStyle+' '+s.paragraphs[2].pointSize);}
doc.save();log.join('\n')}catch(e){'ERROR line '+e.line+': '+e.message}
