// save_converted.jsx args: [srcIndd, outIndd] -> opens a (possibly older-version) document and saves it as outIndd, left open
app.scriptPreferences.userInteractionLevel=UserInteractionLevels.NEVER_INTERACT;
var d=app.open(File(arguments[0]),true); d.save(File(arguments[1]));
app.scriptPreferences.userInteractionLevel=UserInteractionLevels.INTERACT_WITH_ALL;
'saved '+d.name+' pages='+d.pages.length;
