// check_book.jsx args:[docPath, outJson, chapterToDumpText(optional), dumpTextPath(optional)]
// Whole-book integrity snapshot: per chapter opener page/master, body masters, text fingerprint; overset; missing links.
var __r;
try{
function q(s){return '"'+String(s).replace(/\\/g,'\\\\').replace(/"/g,'\\"').replace(/[\r\n\t]/g,' ')+'"';}
function J(o){if(o===null||o===undefined)return 'null';if(typeof o==='number'||typeof o==='boolean')return String(o);if(typeof o==='string')return q(o);
 if(o instanceof Array){var a=[];for(var i=0;i<o.length;i++)a.push(J(o[i]));return '['+a.join(',')+']';}var r=[];for(var k in o)if(o.hasOwnProperty(k))r.push(q(k)+':'+J(o[k]));return '{'+r.join(',')+'}';}
function hash(s){var h=0;for(var i=0;i<s.length;i++){h=((h<<5)-h+s.charCodeAt(i))|0;}return h;}
var f=File(arguments[0]),doc=null;for(var i=0;i<app.documents.length;i++){try{if(app.documents[i].fullName.fsName==f.fsName)doc=app.documents[i];}catch(e){}}
doc.recompose();
var st=null,maxLen=0;for(i=0;i<doc.stories.length;i++){var L=doc.stories[i].characters.length;if(L>maxLen){maxLen=L;st=doc.stories[i];}}
var P=st.paragraphs, styles=P.everyItem().appliedParagraphStyle, cps=[];
for(i=0;i<styles.length;i++)if(styles[i].name=='Chapter no')cps.push(i);
var out={pages:doc.pages.length,stories:doc.stories.length,mainOverflows:st.overflows,chapters:[]};
var dumpN=arguments.length>2?parseInt(arguments[2],10):0;
for(var c=0;c<cps.length;c++){
  var a=cps[c], b=(c+1<cps.length)?cps[c+1]-1:P.length-1;
  var rng=st.characters.itemByRange(P[a].characters[0],P[b].characters[-1]);
  var txt=String(rng.contents);
  var tb=rng.tables;for(var t=0;t<tb.length;t++){var cl=tb[t].cells;for(var ci=0;ci<cl.length;ci++)txt+=' '+String(cl[ci].contents);}
  var op=P[a].parentTextFrames[0].parentPage;
  var e=(P[b].contents=='\r'&&b>a)?b-1:b; // last real paragraph (skip the empty page-break paragraph)
  var lp=P[e].parentTextFrames.length?P[e].parentTextFrames[0].parentPage:null;
  var masters={};
  if(lp)for(var k=op.documentOffset+1;k<=lp.documentOffset;k++){var m=doc.pages[k].appliedMaster;masters[m?m.name:'[None]']=1;}
  var ml=[];for(var mk in masters)ml.push(mk);
  out.chapters.push({n:c+1,title:String(P[a+1].contents).replace(/\s+$/,''),opener:op.name,openerMaster:op.appliedMaster?op.appliedMaster.name:'[None]',
    last:lp?lp.name:'OVERSET',pageCount:lp?lp.documentOffset-op.documentOffset+1:-1,bodyMasters:ml,textLen:txt.length,textHash:hash(txt)});
  if(dumpN==c+1){var fo=File(arguments[3]);fo.encoding='UTF-8';fo.open('w');fo.write(txt);fo.close();}
}
var miss=0;for(i=0;i<doc.links.length;i++)if(doc.links[i].status==LinkStatus.LINK_MISSING)miss++;
out.missingLinks=miss;
var fo2=File(arguments[1]);fo2.encoding='UTF-8';fo2.open('w');fo2.write(J(out));fo2.close();
__r='ok chapters='+out.chapters.length+' pages='+out.pages;
}catch(e){__r='ERROR line '+e.line+': '+e.message;}
__r;
