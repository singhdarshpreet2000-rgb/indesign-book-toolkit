// add_pages_bulk.jsx args:[count]  Adds <count> pages at the end with a threaded text frame each, WITHOUT testing overflow in the loop
// (testing st.overflows after every page forced a full recompose of ~150 pages and ran >1 hour). ES3/CS6.
try{
var doc=(function(){for(var z=0;z<app.documents.length;z++){var q='';try{q=String(app.documents[z].fullName.fsName).replace(/\\/g,'/');}catch(e){continue;}if(q.indexOf('/output/')>=0&&/\.indd$/i.test(q))return app.documents[z];}throw new Error('no output/ working copy open');})();var st=null,mx=0,i;
for(i=0;i<doc.stories.length;i++){if(doc.stories[i].paragraphs.length>mx){mx=doc.stories[i].paragraphs.length;st=doc.stories[i];}}
var cnt=parseInt(arguments[0]||12,10);
var lastF=st.textContainers[st.textContainers.length-1];
for(i=0;i<cnt;i++){var np=doc.pages.add(LocationOptions.AT_END);
 try{np.appliedMaster=doc.masterSpreads.itemByName('A-Master');}catch(e){}
 var nf=lastF.duplicate(np);lastF.nextTextFrame=nf;lastF=nf;}
doc.save();
'added '+cnt+' pages; total='+doc.pages.length+' frames='+st.textContainers.length+' overflows='+st.overflows
}catch(e){'ERROR line '+e.line+': '+e.message}
