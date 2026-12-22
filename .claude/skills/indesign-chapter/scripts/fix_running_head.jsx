// fix_running_head.jsx  Condenses the running-head text on the right-hand A-Master page (8 pt, 85% width) so long lesson titles stay on one line
// and no longer overprint the page number. Only the master frame that holds the 'Running Header' variable is touched. ES3/CS6.
try{var d=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();app.scriptPreferences.measurementUnit=MeasurementUnits.POINTS;
var m=d.masterSpreads.itemByName('A-Master').pages[1];var n=0;
for(var k=0;k<m.textFrames.length;k++){var f=m.textFrames[k];if(f.textVariableInstances.length>0){var tx=f.texts[0];tx.pointSize=8;tx.horizontalScale=85;n++;}}
d.save();'running-head frames condensed: '+n}catch(e){'ERROR line '+e.line+': '+e.message}
