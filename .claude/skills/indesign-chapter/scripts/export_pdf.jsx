// export_pdf.jsx args:[docPath, outPdf, pageRange e.g. "133-146"]
var f=File(arguments[0]),doc=null;for(var i=0;i<app.documents.length;i++){try{if(app.documents[i].fullName.fsName==f.fsName)doc=app.documents[i];}catch(e){}}
var pp=app.pdfExportPreferences;pp.pageRange=arguments[2];pp.exportReaderSpreads=false;
app.scriptPreferences.userInteractionLevel=UserInteractionLevels.NEVER_INTERACT;
doc.exportFile(ExportFormat.PDF_TYPE,File(arguments[1]),false,app.pdfExportPresets.itemByName('[High Quality Print]'));
app.scriptPreferences.userInteractionLevel=UserInteractionLevels.INTERACT_WITH_ALL;
pp.pageRange=PageRange.ALL_PAGES;'pdf ok';
