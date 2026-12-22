// fit_figs.jsx args:[cfg, planTsv, fromChapter] - upright figures: crop to the plan box (removes the baked-in caption), landscape up to
// maxLandscapeW, portrait up to maxPortraitW/maxH; shrink (not below minFrac) so figure AND caption stay on the current page.
// plan rows: key top left bottom right pxW pxH
#include "lib.jsxinc"
var o=[];
try{loadCfg(arguments[0]);var doc=workDoc(),st=mainStory(doc),FG=CFG.figures,FIG=new RegExp(CFG.patterns.figureCaption),first=Number(arguments[2]);
var rows=readText(arguments[1]).split(/\r?\n/),plan={};for(var i=0;i<rows.length;i++){var c=rows[i].split('\t');if(c.length>=7)plan[c[0]]=c;}
doc.textPreferences.smartTextReflow=false;
var ps=st.paragraphs.everyItem().getElements(),tx=st.paragraphs.everyItem().contents,todo=[];
for(var i=1;i<ps.length-1;i++){if(tx[i].indexOf('\uFFFC')<0||tx[i].replace(/[\uFFFC\r\s]/g,'')!=='')continue;var m=tx[i+1].match(FIG);if(!m)continue;
 var key='fig'+m[2].replace('.','_');if(plan[key]&&Number(m[2].split('.')[0])>=first&&ps[i].allGraphics.length)todo.push([i,key]);}
function size(p,P,target){var G=p.allGraphics[0],F=G.parent,top=Number(P[1]),left=Number(P[2]),bot=Number(P[3]),right=Number(P[4]),gb;
 F.rotationAngle=0;try{var b0=F.geometricBounds;F.geometricBounds=[b0[0],b0[1],b0[0]+20,b0[1]+20];}catch(x){}
 var ppi=72;try{ppi=G.actualPpi[0];}catch(x){}var nw=Number(P[5])*72/ppi,nh=Number(P[6])*72/ppi,vw=(right-left)*nw,vh=(bot-top)*nh,s=target/vw;
 // never let an inline object exceed the page, even temporarily: crop at a safe size, then transform up
 var safe=Math.min(s,300/nw,400/nh),placed=false;
 try{var c0=F.geometricBounds,box=[c0[0],c0[1],c0[0]+safe*nh,c0[1]+safe*nw];F.geometricBounds=box;G.geometricBounds=box;placed=true;}catch(x){}
 if(!placed){G.horizontalScale=safe*100;G.verticalScale=safe*100;F.fit(FitOptions.FRAME_TO_CONTENT);}
 try{gb=G.geometricBounds;}catch(x){doc.recompose();gb=G.geometricBounds;}
 var gw=gb[3]-gb[1],gh=gb[2]-gb[0];F.geometricBounds=[gb[0]+top*gh,gb[1]+left*gw,gb[0]+bot*gh,gb[1]+right*gw];
 if(s>safe*1.0001)F.transform(CoordinateSpaces.PASTEBOARD_COORDINATES,AnchorPoint.TOP_LEFT_ANCHOR,app.transformationMatrices.add({horizontalScaleFactor:s/safe,verticalScaleFactor:s/safe}));
 var fb=F.geometricBounds;F.strokeWeight=FG.stroke;p.leading=(fb[2]-fb[0])+2;p.spaceBefore=4;p.spaceAfter=4;p.justification=Justification.CENTER_ALIGN;p.keepWithNext=1;return [vw,vh];}
function state(i){st.recompose();var a=pageOff(ps[i-1].characters[-1]),b=pageOff(ps[i].characters[0]),c=pageOff(ps[i+1].characters[-1]);return {prev:a,fig:b,cap:c,ok:a==b&&b==c&&a>=0};}
o.push('figures to fit: '+todo.length);
for(var n=0;n<todo.length;n++){var i=todo[n][0],key=todo[n][1],P=plan[key],p=ps[i];
 try{var d=size(p,P,100),asp=d[0]/d[1],nat=asp>1.15?Math.min(FG.maxLandscapeW,FG.maxH*asp):Math.min(FG.maxPortraitW,FG.maxH*asp),res='natural';
  size(p,P,nat);var r=state(i);
  if(!r.ok&&r.prev>=0&&r.fig>r.prev){var lo=nat*(asp>1.15?FG.minFracLandscape:FG.minFracPortrait),hi=nat,best=-1;size(p,P,lo);
   if(state(i).ok){best=lo;for(var it=0;it<6;it++){var mid=(lo+hi)/2;size(p,P,mid);if(state(i).ok){best=mid;lo=mid;}else hi=mid;}size(p,P,best);
    if(state(i).ok)res='fitted '+Math.round(best/nat*100)+'%';else{size(p,P,nat);res='next page';}}
   else{size(p,P,nat);res='next page (space too small)';}}
  else if(!r.ok&&r.fig>=0&&r.cap>r.fig){var w=nat;for(var it=0;it<8&&!state(i).ok;it++){w*=0.93;size(p,P,w);}res='shrunk for caption '+Math.round(w/nat*100)+'%';}
  var fb=p.allGraphics[0].parent.geometricBounds;o.push(key+' '+Math.round(fb[3]-fb[1])+'x'+Math.round(fb[2]-fb[0])+' '+res);}
 catch(x){o.push(key+' FAILED line '+x.line+': '+x.message);}}
doc.save();o.join('\n')+'\nSAVED';}catch(e){'ERROR line '+e.line+': '+e.message+'\n'+o.join('\n')}
