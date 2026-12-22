// fit_unit_banners.jsx  Grows each unit banner frame (keeping it vertically centred) until its text no longer overflows. ES3/CS6.
try{var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;var log=[];
for(var i=0;i<doc.stories.length;i++){var s=doc.stories[i];if(s.id===8221||s.paragraphs.length!==3)continue;if(!/^\s*Unit-/.test(s.paragraphs[1].contents))continue;
 var f=s.textContainers[0];var gb=f.geometricBounds;var cy=(gb[0]+gb[2])/2;var h=gb[2]-gb[0];var n=0;
 while(f.overflows&&n<30){h+=14;f.geometricBounds=[cy-h/2,gb[1],cy+h/2,gb[3]];n++;}
 log.push(s.paragraphs[1].contents.substr(0,8).replace(/[\r\n]/g,'')+' page '+f.parentPage.name+' height '+Math.round(h)+' overflow='+f.overflows);}
doc.save();log.join('\n')}catch(e){'ERROR line '+e.line+': '+e.message}
