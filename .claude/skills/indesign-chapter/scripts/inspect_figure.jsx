// inspect_figure.jsx args:[docName, storyId, paraIdx] - frame stroke & paragraph border of an inline figure
var doc=app.documents.itemByName(arguments[0]);var st=doc.stories.itemByID(parseInt(arguments[1],10));var p=st.paragraphs[parseInt(arguments[2],10)];
var r=[];var g=p.allGraphics[0],fr=g.parent;
r.push('frame stroke='+fr.strokeWeight+' color='+fr.strokeColor.name+' objStyle='+fr.appliedObjectStyle.name);
try{r.push('paraBorder='+p.paragraphBorderOn+' paraShading='+p.paragraphShadingOn+' ruleAbove='+p.ruleAboveOn+' ruleBelow='+p.ruleBelowOn);}catch(e){r.push(e);}
var bs=doc.objectStyles.itemByName('[Basic Graphics Frame]');r.push('basicGraphicsFrame stroke='+bs.strokeWeight+' '+bs.strokeColor.name);
r.join('\n');
