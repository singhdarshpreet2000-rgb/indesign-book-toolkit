// export_text.jsx  args: [docPathOrName, outFile]
// Dumps the main story (the threaded story holding the chapters) one paragraph per line.
// Anchored tables are written inline: 1x1 boxes as "[box] text", grids as "[table] c1 | c2 | ...".
// Forced line breaks become the two characters \n so one paragraph stays on one line.
var a=arguments[0], doc=null;
for(var i=0;i<app.documents.length;i++){var d=app.documents[i];var fn='';try{fn=d.fullName.fsName;}catch(e){}
  if(d.name==a||fn==File(a).fsName)doc=d;}
if(!doc){app.scriptPreferences.userInteractionLevel=UserInteractionLevels.NEVER_INTERACT;doc=app.open(File(a),false);app.scriptPreferences.userInteractionLevel=UserInteractionLevels.INTERACT_WITH_ALL;}
var st=null,mx=0;for(i=0;i<doc.stories.length;i++){var L=doc.stories[i].characters.length;if(L>mx){mx=L;st=doc.stories[i];}}
var P=st.paragraphs, con=P.everyItem().contents, out=[];
var TA=String.fromCharCode(22);
var tables=st.tables.everyItem().getElements(), tIdx=0;
function cellText(c){return String(c.contents).split('\r').join(' ').split('\n').join(' ');}
for(i=0;i<con.length;i++){var s=String(con[i]);
  if(s.indexOf(TA)>=0){var parts=s.split(TA),line='';
    for(var k=0;k<parts.length;k++){line+=parts[k];if(k<parts.length-1){var t=tables[tIdx++];var cs=t.cells.everyItem().getElements(),arr=[];
        for(var c=0;c<cs.length;c++)arr.push(cellText(cs[c]));
        line+=(cs.length==1?'[box] '+arr[0]:'[table] '+arr.join(' | '))+' ';}}
    s=line;}
  s=s.split('\r').join('').split('\n').join('\\n').split(String.fromCharCode(0xFEFF)).join('');
  out.push(s);}
var f=File(arguments[1]);f.encoding='UTF-8';f.open('w');f.write(out.join('\n'));f.close();
'paragraphs='+out.length+' tables='+tIdx+'/'+tables.length+' story='+st.id;
