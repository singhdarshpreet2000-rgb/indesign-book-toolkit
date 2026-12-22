var d=app.open(File(arguments[0]),false),R=[],i,e=0; for(i=0;i<d.links.length;i++) if(d.links[i].status==LinkStatus.LINK_EMBEDDED) e++;
R.push('embedded '+e+'/'+d.links.length);
for(i=0;i<d.stories.length;i++){var s=d.stories[i]; if(!s.overflows) continue; var t=s.textContainers,l=t[t.length-1],c=l.characters; var k=c.length?c[-1].index:-1;
 R.push('page '+l.parentPage.name+' lost '+(s.length-1-k)+' chars: '+s.contents.substr(k+1,80)); for(var j=Math.max(0,t.length-15);j<t.length;j++){var q=t[j]; R.push(q.parentPage.name+' '+q.paragraphs.length+' '+(q.characters.length?q.paragraphs[0].contents.substr(0,30):'')+' vj '+q.textFramePreferences.verticalJustification);} }
d.close(SaveOptions.NO); R.join('\n');
