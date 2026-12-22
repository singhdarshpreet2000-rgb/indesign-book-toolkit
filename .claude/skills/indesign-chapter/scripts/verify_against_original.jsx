// verify_against_original.jsx  args:[originalIndd, finalIndd]  READ-ONLY. Compares the final book with the untouched original:
// (1) main story text (whitespace/anchors ignored; the bullet glyph U+2022 -> 'o' is the only allowed character change), per lesson
// (2) every table cell, (3) every other story (unit banners etc.) as a multiset, (4) inline graphics count. Opens both without windows, closes both.
try{
function op(p){app.scriptPreferences.userInteractionLevel=UserInteractionLevels.NEVER_INTERACT;var d=app.open(File(p),false);app.scriptPreferences.userInteractionLevel=UserInteractionLevels.INTERACT_WITH_ALL;return d;}
function big(d){var s=null,mx=0;for(var z=0;z<d.stories.length;z++){if(d.stories[z].paragraphs.length>mx){mx=d.stories[z].paragraphs.length;s=d.stories[z];}}return s;}
function norm(s){return s.replace(/[\s\u0016\uFFFC\u00A0\u2028\u2029\u0003]/g,'').replace(/\u2022/g,'o');}
function lessons(s){var t=s.contents,parts={},re=/Lesson Plan\s*(\d+)/g,m,idx=[];while((m=re.exec(t))!==null)idx.push([parseInt(m[1],10),m.index]);
 for(var q=0;q<idx.length;q++){parts[idx[q][0]]=norm(t.substring(idx[q][1],q+1<idx.length?idx[q+1][1]:t.length));}return parts;}
function tables(s){var o=[];for(var a=0;a<s.tables.length;a++){var tb=s.tables[a],r=[];for(var b=0;b<tb.rows.length;b++){var c=[];for(var k=0;k<tb.rows[b].cells.length;k++)c.push(tb.rows[b].cells[k].contents);r.push(c.join('|'));}o.push(norm(r.join('#')));}return o;}
function others(d,bs){var o=[];for(var a=0;a<d.stories.length;a++){var s=d.stories[a];if(s.id===bs.id)continue;var t=norm(s.contents);if(t!=='')o.push(t);}o.sort();return o;}
function snap(p){var d=op(p);var s=big(d);var r={pages:d.pages.length,all:norm(s.contents),les:lessons(s),tbl:tables(s),oth:others(d,s),g:(s.contents.match(/\uFFFC/g)||[]).length,chars:s.contents.length};d.close(SaveOptions.NO);return r;}
var A=snap(arguments[0]),B=snap(arguments[1]),log=[],bad=0;
log.push('pages original='+A.pages+' final='+B.pages);
log.push('MAIN STORY TEXT: '+(A.all===B.all?'PASS':'FAIL')+' ('+A.all.length+' vs '+B.all.length+' non-space chars)');if(A.all!==B.all)bad++;
var lb=[];for(var L=1;L<=25;L++){if(A.les[L]!==B.les[L]){lb.push(L);}}log.push('PER LESSON (1-25): '+(lb.length?'FAIL in '+lb.join(','):'PASS all 25'));bad+=lb.length;
var tb=0;if(A.tbl.length!==B.tbl.length)tb++;for(var q=0;q<A.tbl.length;q++){if(A.tbl[q]!==B.tbl[q])tb++;}log.push('TABLES ('+A.tbl.length+'): '+(tb?'FAIL '+tb:'PASS every cell'));bad+=tb;
var ot=(A.oth.join('#')===B.oth.join('#'));log.push('OTHER STORIES (unit banners, running heads etc., '+A.oth.length+' vs '+B.oth.length+'): '+(ot?'PASS':'FAIL'));if(!ot){bad++;var ma=[],q2;for(q2=0;q2<A.oth.length;q2++)ma.push(A.oth[q2].substr(0,30));var mb=[];for(q2=0;q2<B.oth.length;q2++)mb.push(B.oth[q2].substr(0,30));log.push('  orig: '+ma.join(' ; '));log.push('  final: '+mb.join(' ; '));}
log.push('INLINE GRAPHICS: '+(A.g===B.g?'PASS ('+A.g+')':'FAIL '+A.g+' vs '+B.g));if(A.g!==B.g)bad++;
log.push(bad?'RESULT: FAIL':'RESULT: PASS');log.join('\n')
}catch(e){'ERROR line '+e.line+': '+e.message}
