// close_target.jsx args: [targetPath] -> closes the target doc if open (discarding changes); reports modified state
var T=File(arguments[0]),o=[];
for(var i=app.documents.length-1;i>=0;i--){var d=app.documents[i];var fn='';try{fn=d.fullName.fsName;}catch(e){}
  if(fn==T.fsName){var nm=d.name,mod=d.modified;d.close(SaveOptions.NO);o.push('closed '+nm+' modified='+mod);}}
o.length?o.join(';'):'not open';
