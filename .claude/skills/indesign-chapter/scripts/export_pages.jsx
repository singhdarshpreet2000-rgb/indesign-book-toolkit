// export_pages.jsx args:[docPath, outDir, firstOffset, lastOffset, dpi]  exports pages (0-based document offsets)
// as PNG (InDesign CC and later) or JPEG (InDesign CS6 and earlier have no PNG export). Returns "fmt=png|jpg ...".
var f=File(arguments[0]),doc=null;for(var i=0;i<app.documents.length;i++){try{if(app.documents[i].fullName.fsName==f.fsName)doc=app.documents[i];}catch(e){}}
var out=arguments[1],a=parseInt(arguments[2],10),b=parseInt(arguments[3],10),dpi=parseInt(arguments[4]||'100',10);
Folder(out).create();
var png=false;try{png=(ExportFormat.PNG_FORMAT!==undefined);}catch(e){png=false;}
var pr;
if(png){pr=app.pngExportPreferences;pr.exportResolution=dpi;pr.pngQuality=PNGQualityEnum.HIGH;pr.antiAlias=true;pr.pngExportRange=PNGExportRangeEnum.EXPORT_RANGE;pr.exportingSpread=false;}
else{pr=app.jpegExportPreferences;pr.exportResolution=dpi;pr.jpegQuality=JPEGOptionsQuality.HIGH;pr.jpegExportRange=ExportRangeOrAllPages.EXPORT_RANGE;pr.exportingSpread=false;}
var ext=png?'.png':'.jpg',names=[];
for(var k=a;k<=b;k++){var pg=doc.pages[k];pr.pageString=pg.name;var fn=out+'/p'+('000'+pg.name).slice(-3)+ext;
  doc.exportFile(png?ExportFormat.PNG_FORMAT:ExportFormat.JPG,File(fn),false);names.push(pg.name+':'+(pg.appliedMaster?pg.appliedMaster.name:'None'));}
'fmt='+(png?'png':'jpg')+' '+names.join(' ');
