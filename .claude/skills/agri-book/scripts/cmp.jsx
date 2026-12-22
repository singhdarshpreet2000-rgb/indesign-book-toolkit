var A=arguments,R=[],D=[],i,k; app.scriptPreferences.userInteractionLevel=UserInteractionLevels.NEVER_INTERACT;
function M(d){var m=null,s=d.stories;for(var i=0;i<s.length;i++)if(!m||s[i].length>m.length)m=s[i];return m;}
for(k=0;k<2;k++){D[k]=app.open(File(A[k]),false);}
var a=M(D[0]).textContainers,b=M(D[1]).textContainers,n=0;
R.push('len '+M(D[0]).length+' '+M(D[1]).length);
for(i=0;i<a.length&&n<1;i++){var x=a[i].characters[-1].index,y=b[i].characters[-1].index; if(x==y)continue; n++; R.push('page '+(i+1)+' ends '+x+' / '+y);
 for(k=0;k<2;k++){var f=k?b[i]:a[i],p=f.paragraphs,o=[]; for(var j=0;j<p.length;j++){var q=p[j],l=q.lines; o.push(q.contents.substr(0,14).replace(/[\r\n\t]/g,' ')+'|'+l.length+'|sb'+q.spaceBefore.toFixed(1)+'|ld'+(typeof q.leading=='number'?q.leading.toFixed(1):'A')+'|'+l[0].baseline.toFixed(1)+(q.tables.length?'|T'+q.tables[0].height.toFixed(1)+' r'+q.tables[0].rows.length:''));} R.push((k?'IDML ':'INDD ')+o.join('\n     '));}}
for(k=0;k<2;k++)D[k].close(SaveOptions.NO); R.join('\n');
