// format_chapter.jsx args:[cfg, chapter, dry|apply] - apply the house paragraph/run/table styles to one raw chapter that sits in the
// threaded story. Classifies by text pattern. Whitespace-only structure edits + title prefix removal + "Fig N" -> "Figure N: ".
// Word-for-word check (body + table cells); saves only on PASS.
#include "lib.jsxinc"
var out=[],log=[];
try{
loadCfg(arguments[0]);var N=Number(arguments[1]),mode=arguments[2]||'dry',doc=workDoc(),st=mainStory(doc),T0=CFG.tables,TX=CFG.text,PT=CFG.patterns;
var S={};for(var k in CFG.styles){var s0=doc.paragraphStyles.itemByName(CFG.styles[k]);if(!s0.isValid)throw Error('missing paragraph style: '+CFG.styles[k]);S[k]=s0;}
var INK=doc.swatches.itemByName(CFG.swatches.text),REV=doc.swatches.itemByName(CFG.swatches.reverse),SHADE=doc.swatches.itemByName(CFG.swatches.shade);
function RX(s,f){return new RegExp(String(s).replace('{N}',N),f||'');}
var FIG=RX(PT.figureCaption),RAW=RX(PT.rawTitle),END=RX(PT.chapterEnd),LO=RX(PT.objectivesStart),BOX=RX(PT.boxStart);
function trimR(s){return s.replace(/[\r\n]+$/,'');}
function blank(s){return s.replace(/[\s\u00A0]/g,'')==='';}
function N2(s){return norm(s).replace(/(Figure|Fig\.?)(\d+\.\d+)[:.]?/g,'Fig$2');}
function range(){var all=st.paragraphs.everyItem().getElements(),tx=st.paragraphs.everyItem().contents,t=-1,e=-1;
 for(var i=0;i<all.length;i++){if(t<0){if(RAW.test(tx[i]))t=i;else if(isBanner(all[i])&&bannerNo(all[i])==N)t=i+1;}
  else if(i>t&&(END.test(tx[i])||isBanner(all[i]))){e=i-1;break;}}
 if(t<0)throw Error('chapter '+N+' not found');if(e<0)e=all.length-1;
 // a blank opener line before the next banner belongs to the next chapter
 return {t:t,e:e,tx:tx};}
function snap(a,b,drop){var s='',tb='';for(var i=a;i<=b;i++){var p=st.paragraphs[i],c=p.contents;if(drop&&i==a)c=c.replace(RAW,'');s+=c;
 for(var k=0;k<p.tables.length;k++){var C=p.tables[k].cells.everyItem().getElements();for(var q=0;q<C.length;q++)tb+=cellText(C[q])+'|';}}return {b:N2(s),c:N2(tb)};}
var R=range(),t=R.t,e=R.e,hasBan=t>0&&isBanner(st.paragraphs[t-1]);
out.push('chapter '+N+': title para '+t+', end '+e+', banner '+(hasBan?'yes':'no'));
var before=snap(t,e,true);
// ---- structure (backwards)
var plan=[];for(var i=e;i>t;i--){var c=trimR(R.tx[i]);
 if(blank(c)&&c.indexOf('\uFFFC')<0&&c.indexOf('\u0016')<0){if(i!=e)plan.push(['DEL',i]);continue;}
 if(c.indexOf('\uFFFC')===0&&c.length>1)plan.push(['SPLIT',i]);
 var m=c.match(FIG);if(m&&!/^Figure \d+\.\d+: /.test(c))plan.push(['LABEL',i,m[0],m[2]]);}
for(var z=0;z<plan.length;z++)log.push(plan[z].join(' | '));
if(mode=='apply'){var nd=0,ns=0;
 for(var z=0;z<plan.length;z++){var P=plan[z],p=st.paragraphs[P[1]];
  if(P[0]=='DEL'){p.characters.itemByRange(0,p.characters.length-1).remove();nd++;}
  else if(P[0]=='SPLIT'){p.insertionPoints[1].contents='\r';st.paragraphs[P[1]+1].move(LocationOptions.BEFORE,st.paragraphs[P[1]].insertionPoints[0]);ns++;}
  else p.characters.itemByRange(0,P[2].length-1).contents='Figure '+P[3]+': ';}
 var tp=st.paragraphs[t],m2=tp.contents.match(RAW);if(m2){tp.characters.itemByRange(0,m2[0].length-1).remove();log.push('title prefix removed');}
 e=e-nd+ns;
 if(!hasBan){var all=st.paragraphs.everyItem().getElements(),src=null;for(var z=0;z<all.length&&!src;z++)if(isBanner(all[z]))src=all[z];
  if(!src)throw Error('no existing banner to copy');src.duplicate(LocationOptions.BEFORE,st.paragraphs[t].insertionPoints[0]);
  st.paragraphs[t].tables[0].cells[1].texts[0].contents=String(N);t++;e++;log.push('banner added');}
 var bp=st.paragraphs[t-1],BR=[SpecialCharacters.PAGE_BREAK,SpecialCharacters.COLUMN_BREAK,SpecialCharacters.FRAME_BREAK,SpecialCharacters.ODD_PAGE_BREAK,SpecialCharacters.EVEN_PAGE_BREAK];
 // Word breaks inside the chapter and on the banner -> plain returns
 for(var i=e;i>=t-2&&i>=0;i--){var ch=st.paragraphs[i].characters.everyItem().getElements();for(var y=ch.length-1;y>=0;y--){var c1=ch[y].contents;for(var b=0;b<BR.length;b++)if(c1==BR[b]){if(y==ch.length-1)ch[y].contents='\r';else ch[y].remove();log.push('break char replaced P'+i);break;}}}
 bp=st.paragraphs[t-1];var pv=st.paragraphs[t-2],pvBlank=blank(trimR(pv.contents))&&pv.startParagraph!=StartParagraph.ANYWHERE;
 if(bp.startParagraph!=StartParagraph.NEXT_ODD_PAGE){
  if(TX.openerBlankLine){if(!blank(trimR(pv.contents))){bp.insertionPoints[0].contents='\r';var nb=st.paragraphs[t-1];nb.applyParagraphStyle(S.body,true);nb.startParagraph=StartParagraph.NEXT_PAGE;t++;e++;log.push('opener blank line added');}
    else pv.startParagraph=StartParagraph.NEXT_PAGE; st.paragraphs[t-1].startParagraph=StartParagraph.ANYWHERE;}
  else bp.startParagraph=pvBlank?StartParagraph.ANYWHERE:StartParagraph.NEXT_PAGE;}
}
// ---- paragraph styles + runs
function face(fs,bold){var b=/Bold|Semibold|Black/i.test(fs),it=/Italic|Oblique/i.test(fs);if(bold===true)b=true;if(bold===false)b=false;
 if(b&&it)return 'Bold Italic';if(b)return 'Bold';if(it)return 'Italic';return 'Regular';}
// boldMode: null keep, true all, false none, 'term' bold up to termEnd. Bold/italic runs are preserved.
function runs(p,fam,size,color,bm,termEnd){var par=p.parent,a=p.characters[0].index,b=a+p.characters.length;
 var rs=p.textStyleRanges.everyItem().getElements(),todo=[];
 for(var r=0;r<rs.length;r++){var ra=rs[r].characters[0].index,rb=ra+rs[r].characters.length,x=Math.max(a,ra),y=Math.min(b,rb);if(y>x)todo.push([x,y,rs[r].appliedFont.fontFamily,rs[r].fontStyle]);}
 for(var r=0;r<todo.length;r++){var q=todo[r],pc=[[q[0],q[1]]];if(bm=='term'){var cut=a+termEnd;if(q[0]<cut&&q[1]>cut)pc=[[q[0],cut],[cut,q[1]]];}
  for(var w=0;w<pc.length;w++){var s=pc[w][0],en=pc[w][1],tx=par.characters.itemByRange(s,en-1),str=String(tx.contents);
   var bul=/^[\u2022\t ]+$/.test(str)&&str.indexOf('\u2022')>=0,bold=bm;if(bm=='term')bold=(s<a+termEnd);
   var f=bul?CFG.fonts.bullet:(fam||q[2]),fs=bul?'Regular':face(q[3],bold);
   try{tx.appliedFont=app.fonts.itemByName(f+'\t'+fs);}catch(x1){try{tx.appliedFont=f;tx.fontStyle=fs;}catch(x2){}}
   if(size)tx.pointSize=size;if(color)tx.fillColor=color;}}}
function ap(p,style,keep){p.applyParagraphStyle(style,!keep);if(keep)p.clearOverrides(OverrideType.PARAGRAPH_ONLY);}
var SEC={review:RX(PT.sections.review,'i'),key:RX(PT.sections.key,'i'),refs:RX(PT.sections.refs,'i')};
var section='body',prev='',cls=[],F=CFG.fonts,SZ=CFG.sizes;
for(var i=t;i<=e;i++){var p=st.paragraphs[i],c=trimR(p.contents),ty;
 if(i==t)ty='TITLE';else if(c.indexOf('\u0016')>=0)ty='TABLEPARA';else if(blank(c))ty=(i==e?'ENDBLANK':'EMPTY');
 else if(c.indexOf('\uFFFC')>=0&&c.replace(/[\uFFFC\s]/g,'')==='')ty='FIG';
 else if(/^\d+\.\d+\.\d+\.?(\s|(?=[A-Z]))/.test(c)&&c.length<160)ty='H2';
 else if(/^\d+\.\d+\.?(\s|(?=[A-Z]))/.test(c)&&c.length<120){ty='H1';if(SEC.review.test(c))section='review';else if(SEC.key.test(c))section='key';else if(SEC.refs.test(c))section='refs';else section='body';}
 else if(FIG.test(c))ty='FIGCAP';else if(/^Table\s+\d+\.\d+/.test(c))ty='TABCAP';
 else if(section=='review'){if(/Questions/i.test(c)&&!/^\d+\.\t/.test(c))ty='GROUP';else ty='LIST';}
 else if(section=='key'){if(/ [-\u2013\u2014] /.test(c))ty='TERM';else ty='GROUP';}
 else if(section=='refs'){if(!/\(\d{4}|\d{4}\)|\d{4}[a-z]?\.|http|www\./.test(c)&&c.length<70)ty='GROUP';else ty='REF';}
 else if(/^\d+\.\t/.test(c))ty='LIST';
 else if(/^[\u2022\u25CF\u25AA\-o]\s*\t/.test(c)||/^[\u2022\u25CF\u25AA]\s*\S/.test(c)||/^[-\u2013]\s+\S/.test(c))ty='BULLET';else ty='BODY';
 cls.push(i+'\t'+ty+'\t'+c.substr(0,70).replace(/\t/g,'<T>').replace(/\uFFFC/g,'<IMG>').replace(/\u0016/g,'<TBL>'));
 if(mode!='apply'){prev=ty;continue;}
 if(ty=='TITLE'){ap(p,S.title,false);p.startParagraph=StartParagraph.ANYWHERE;var tt=trimR(p.contents);
   if(TX.titleBreakOver&&tt.length>TX.titleBreakOver&&tt.indexOf('\n')<0){var re=/(: )|( and )|( in )|( of )|( through )|( for )/g,mm,best=-1,bd=999;
    while((mm=re.exec(tt))!==null){var pos=mm[1]?mm.index+2:mm.index+1,d=Math.abs(pos-tt.length/2);if(d<bd){bd=d;best=pos;}}
    if(best>8&&best<tt.length-8){p.insertionPoints[best].contents='\n';log.push('title balanced at '+best);}}}
 else if(ty=='H1'||ty=='H2'){ap(p,ty=='H1'?S.h1:S.h2,true);runs(p,F.heading,null,INK,true);p.keepWithNext=TX.headingKeepWithNext;p.keepLinesTogether=true;p.keepAllLinesTogether=true;
   if((ty=='H2'&&prev=='H1')||prev=='TITLE')p.spaceBefore=0;}
 else if(ty=='BODY'){ap(p,S.body,true);runs(p,F.body,SZ.body,INK,null);if(c.length<90&&/:\s*$/.test(c))p.keepWithNext=2;}
 else if(ty=='LIST'||ty=='BULLET'||ty=='REF'){ap(p,S.list,true);runs(p,F.body,SZ.body,INK,ty=='REF'?false:null);if(ty=='BULLET')p.spaceAfter=TX.bulletSpaceAfter;}
 else if(ty=='GROUP'){ap(p,S.list,true);runs(p,F.body,SZ.body,INK,true);p.keepWithNext=2;}
 else if(ty=='TERM'){ap(p,S.list,true);runs(p,F.body,SZ.body,INK,'term',c.match(/ [-\u2013\u2014] /).index);}
 else if(ty=='FIG'){ap(p,S.table,false);p.justification=Justification.CENTER_ALIGN;p.keepWithNext=1;}
 else if(ty=='FIGCAP'||ty=='TABCAP'){ap(p,S.table,true);var lm=c.match(/^(Figure|Fig\.?|Table)\s*\d+\.\d+[:.]?/);runs(p,F.body,SZ.table,INK,'term',lm[0].length);p.justification=Justification.LEFT_JUSTIFIED;
   if(ty=='TABCAP'){p.keepWithNext=2;p.keepLinesTogether=true;p.keepAllLinesTogether=true;}}
 else if(ty=='TABLEPARA'){ap(p,S.body,true);p.leftIndent=0;p.firstLineIndent=0;}
 else if(ty=='ENDBLANK'&&!TX.openerBlankLine){ap(p,S.body,false);p.startParagraph=StartParagraph.NEXT_PAGE;}
 if(ty!='EMPTY'&&ty!='ENDBLANK')prev=ty;}
// ---- tables
var tlog=[];
function edges(C){var s=['top','bottom','left','right'];for(var z=0;z<4;z++){C[s[z]+'EdgeStrokeWeight']=T0.stroke;C[s[z]+'EdgeStrokeColor']=INK;C[s[z]+'EdgeStrokeTint']=100;}}
function width(T){var cols=T.columns.everyItem().getElements(),W=T0.width,tot=0,w=[],k;for(k=0;k<cols.length;k++)tot+=cols[k].width;for(k=0;k<cols.length;k++)w.push(cols[k].width*W/tot);
 var MIN=cols.length>1?Math.min(48,W/cols.length):W;for(var it=0;it<10;it++){var need=0,free=0;for(k=0;k<w.length;k++){if(w[k]<MIN){need+=MIN-w[k];w[k]=MIN;}else free+=w[k]-MIN;}if(need<=0.01)break;for(k=0;k<w.length;k++)if(w[k]>MIN)w[k]-=need*(w[k]-MIN)/free;}
 for(k=0;k<cols.length;k++)cols[k].width=w[k];}
function cellParas(C,pick,size,color,bold,just){var ps=C.paragraphs.everyItem().getElements();for(var q=0;q<ps.length;q++){var P=ps[q];ap(P,pick(P.contents),true);if(just!==null)P.justification=just;runs(P,F.body,size,color,bold);}}
function shrink(T){var C=T.cells.everyItem().getElements(),sz=[8.5,8,7.5],n=0,q,z;DOCX.recompose();for(q=0;q<C.length;q++)if(C[q].overflows)n++;if(!n)return '';
 for(z=0;z<sz.length;z++){for(q=0;q<C.length;q++){C[q].texts[0].pointSize=sz[z];C[q].leftInset=2.5;C[q].rightInset=2.5;}DOCX.recompose();n=0;for(q=0;q<C.length;q++)if(C[q].overflows)n++;if(!n)break;}return ' shrunk '+(n?'STILL OVERFLOWING '+n:'');}
if(mode=='apply'){var loDone=false;
 for(var i=t+1;i<=e;i++){var p=st.paragraphs[i];for(var k=0;k<p.tables.length;k++){var T=p.tables[k],C=T.cells.everyItem().getElements(),c0=cellText(C[0]),kind;
  if(c0==CFG.bannerWord)continue;
  if(!loDone&&C.length==1&&LO.test(c0))kind='OBJ';else if(T.columns.length==1)kind=BOX.test(c0)?'BOX':'BOXCONT';else kind='GRID';if(kind=='OBJ')loDone=true;
  width(T);var rows=T.rows.everyItem().getElements();for(var q=0;q<rows.length;q++){rows[q].autoGrow=true;rows[q].minimumHeight=3;}
  if(T0.headerRows&&T.rows.length>1){try{T.rows[0].rowType=RowTypes.HEADER_ROW;}catch(h){}} // never set headerRowCount
  for(var q=0;q<C.length;q++){edges(C[q]);C[q].fillColor=doc.swatches.itemByName('None');C[q].verticalJustification=VerticalJustification.TOP_ALIGN;
   var tb=kind=='OBJ'?4:T0.insetTB;C[q].topInset=tb;C[q].bottomInset=tb;C[q].leftInset=T0.insetLR;C[q].rightInset=T0.insetLR;}
  if(kind=='GRID'){for(var q=0;q<C.length;q++)cellParas(C[q],function(){return S.table;},SZ.table,INK,C[q].parentRow.index==0?true:null,Justification.LEFT_ALIGN);}
  else if(kind=='OBJ'){T.spaceAfter=T0.objectivesSpaceAfter;C[0].fillColor=SHADE;cellParas(C[0],function(){return S.list;},SZ.objectives,INK,null,null);var lp=C[0].paragraphs.everyItem().getElements();for(var q=0;q<lp.length;q++)lp[q].spaceAfter=3;}
  else{var pick=function(x){return /^(\d+\.|[\u2022o])\s*\t/.test(x)?S.listSmall:S.table;};
   if(kind=='BOX'){var H=T.rows[0].cells[0];H.fillColor=INK;cellParas(H,function(){return S.table;},SZ.table,REV,true,Justification.CENTER_ALIGN);}
   for(var q=(kind=='BOX'?1:0);q<C.length;q++)cellParas(C[q],pick,SZ.table,INK,null,null);}
  tlog.push('P'+i+' '+kind+' '+T.rows.length+'x'+T.columns.length+shrink(T));}}}
var res='';
if(mode=='apply'){var after=snap(t,e,false);var okB=after.b==before.b,okC=after.c==before.c;
 function df(a,b){var x=0;while(x<a.length&&a.charAt(x)==b.charAt(x))x++;return 'before "'+a.substr(Math.max(0,x-30),70)+'" after "'+b.substr(Math.max(0,x-30),70)+'"';}
 if(!okB)res+='BODY DIFF '+df(before.b,after.b)+'\n';if(!okC)res+='TABLE DIFF '+df(before.c,after.c)+'\n';
 res+='verify body='+(okB?'PASS':'FAIL')+' tables='+(okC?'PASS':'FAIL')+'\n';if(okB&&okC){doc.save();res+='SAVED';}else res+='NOT SAVED (close without saving and reopen)';}
out.join('\n')+'\n'+res+'\n== structure\n'+log.join('\n')+'\n== tables\n'+tlog.join('\n')+'\n== classes\n'+cls.join('\n');
}catch(err){'ERROR line '+err.line+': '+err.message+'\n'+out.join('\n')+'\n'+log.join('\n');}
