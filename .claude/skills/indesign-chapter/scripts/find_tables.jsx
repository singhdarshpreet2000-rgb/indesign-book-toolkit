var doc=app.documents.itemByName(arguments[0]);var st=doc.stories.itemByID(parseInt(arguments[1],10));
var t=st.tables,r=[];for(var i=0;i<t.length;i++){var x=t[i];if(x.rows.length<3)continue;var pi=x.storyOffset.paragraphs[0];
var idx=st.characters.itemByRange(0,x.storyOffset.index).paragraphs.length-1;
r.push(idx+' rows='+x.rows.length+' cols='+x.columns.length+' hdr='+x.headerRowCount+' w='+Math.round(x.width)+' pg='+x.storyOffset.parentTextFrames[0].parentPage.name);}
r.join('\n');
