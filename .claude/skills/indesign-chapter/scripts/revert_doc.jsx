// revert_doc.jsx args:[inddPath] - discard unsaved changes by closing without saving (safer than doc.revert) and reopening.
// Matches by full path, so a same-named document elsewhere is never touched.
var f=File(arguments[0]),r='not open';
for(var i=app.documents.length-1;i>=0;i--){var d=app.documents[i],fn='';try{fn=d.fullName.fsName;}catch(e){}
  if(fn==f.fsName){d.close(SaveOptions.NO);r='closed';}}
app.scriptPreferences.userInteractionLevel=UserInteractionLevels.NEVER_INTERACT;var doc=app.open(f,true);app.scriptPreferences.userInteractionLevel=UserInteractionLevels.INTERACT_WITH_ALL;
r+' -> reopened saved='+doc.saved+' pages='+doc.pages.length;
