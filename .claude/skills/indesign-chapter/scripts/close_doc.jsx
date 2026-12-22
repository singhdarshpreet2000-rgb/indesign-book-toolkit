// close_doc.jsx args:[inddPath]  closes THIS file (matched by full path) without saving, plus unsaved converted copies
// of it (same name, never saved). Other documents that merely share the name are left alone.
var f=File(arguments[0]),n=0;
for(var i=app.documents.length-1;i>=0;i--){var d=app.documents[i],fn='';try{fn=d.fullName.fsName;}catch(e){}
  if(fn==f.fsName||(!d.saved&&d.name==decodeURI(f.name))){d.close(SaveOptions.NO);n++;}}
'closed '+n;
