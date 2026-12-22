app.scriptPreferences.userInteractionLevel=UserInteractionLevels.NEVER_INTERACT;
var d=app.open(File(arguments[0]),true);
app.scriptPreferences.userInteractionLevel=UserInteractionLevels.INTERACT_WITH_ALL;
'opened '+d.name+' pages='+d.pages.length;
