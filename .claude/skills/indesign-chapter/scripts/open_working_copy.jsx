// open_working_copy.jsx args:[inddPath]  closes unsaved duplicates of this file name, opens it once and saves (converts) in place
var f=File(arguments[0]),n=0;
for(var i=app.documents.length-1;i>=0;i--){var d=app.documents[i];if(d.name==decodeURI(f.name)&&!d.saved){d.close(SaveOptions.NO);n++;}}
var doc=null;for(i=0;i<app.documents.length;i++){try{if(app.documents[i].saved&&app.documents[i].fullName.fsName==f.fsName)doc=app.documents[i];}catch(e){}}
if(!doc){app.scriptPreferences.userInteractionLevel=UserInteractionLevels.NEVER_INTERACT;doc=app.open(f,true);app.scriptPreferences.userInteractionLevel=UserInteractionLevels.INTERACT_WITH_ALL;
 if(!doc.saved){doc.save(f);} }
'closed '+n+' duplicates; open: '+doc.fullName.fsName+' saved='+doc.saved+' pages='+doc.pages.length;
