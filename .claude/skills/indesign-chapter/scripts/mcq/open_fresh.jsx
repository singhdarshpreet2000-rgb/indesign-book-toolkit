// open_fresh.jsx args: [basePath, targetPath] -> closes both if open, opens base, saves as target (fresh build)
var B=File(arguments[0]),T=File(arguments[1]),o=[];
for(var i=app.documents.length-1;i>=0;i--){var d=app.documents[i];var fn='';try{fn=d.fullName.fsName;}catch(e){}
  if(fn==B.fsName||fn==T.fsName){var nm=d.name;d.close(SaveOptions.NO);o.push('closed '+nm);}}
app.scriptPreferences.userInteractionLevel=UserInteractionLevels.NEVER_INTERACT;
var d=app.open(B,true); d.save(T);
app.scriptPreferences.userInteractionLevel=UserInteractionLevels.INTERACT_WITH_ALL;
o.push('fresh '+d.name+' pages='+d.pages.length); o.join('\n');
