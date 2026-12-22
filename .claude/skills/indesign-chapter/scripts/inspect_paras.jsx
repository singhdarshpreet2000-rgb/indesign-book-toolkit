// inspect_paras.jsx args: [docName, storyId, "i1,i2,..."]  -> detailed dump of given paragraphs
function safe(f){try{return f();}catch(e){return 'ERR:'+e;}}
var doc=app.documents.itemByName(arguments[0]);
var st=doc.stories.itemByID(parseInt(arguments[1],10));
var ids=arguments[2].split(','), out=[];
function codes(s){var r=[];for(var i=0;i<s.length&&i<12;i++)r.push(s.charCodeAt(i).toString(16));return r.join(' ');}
function runs(p){var tr=p.textStyleRanges,r=[];for(var k=0;k<tr.length&&k<8;k++){var t=tr[k];r.push('['+safe(function(){return t.appliedCharacterStyle.name;})+'|'+safe(function(){return t.appliedFont.name;})+'|'+t.pointSize+'] '+String(t.contents).substr(0,30));}return r.join(' // ');}
for(var n=0;n<ids.length;n++){
  var p=st.paragraphs[parseInt(ids[n],10)];
  var s='#'+ids[n]+' '+p.appliedParagraphStyle.name+' codes='+codes(p.contents)+' len='+p.contents.length;
  s+=' list='+String(p.bulletsAndNumberingListType)+' numFmt='+safe(function(){return p.numberingFormat;})+' numStart='+safe(function(){return p.numberingStartAt;})+' cont='+safe(function(){return p.numberingContinue;});
  s+=' fi='+p.firstLineIndent+' li='+p.leftIndent+' sb='+p.spaceBefore+' sa='+p.spaceAfter+' just='+p.justification+' startPara='+p.startParagraph+' keepNext='+p.keepWithNext;
  s+='\n   runs: '+runs(p);
  if(p.tables.length){var t=p.tables[0];s+='\n   TABLE '+t.rows.length+'x'+t.columns.length+' hdr='+t.headerRowCount+' w='+t.width+' cols=';for(var c=0;c<t.columns.length;c++)s+=Math.round(t.columns[c].width)+',';
    for(var ci=0;ci<Math.min(t.cells.length,t.columns.length*2);ci++){var ce=t.cells[ci];s+='\n     cell'+ci+' ['+safe(function(){return ce.appliedCellStyle.name;})+'] fill='+safe(function(){return ce.fillColor.name+'/'+ce.fillTint;})+' stroke='+safe(function(){return ce.topEdgeStrokeWeight+','+ce.leftEdgeStrokeWeight+' '+ce.topEdgeStrokeColor.name;})+' inset='+safe(function(){return ce.topInset+','+ce.leftInset;})+' valign='+safe(function(){return ce.verticalJustification;})+' para='+safe(function(){return ce.paragraphs[0].appliedParagraphStyle.name+'/'+ce.paragraphs[0].justification;})+' runs='+safe(function(){return runs(ce.paragraphs[0]);});}
    s+='\n   tbl spaceBefore='+t.spaceBefore+' spaceAfter='+t.spaceAfter+' align='+safe(function(){return p.justification;});
  }
  out.push(s);
}
out.join('\n');
