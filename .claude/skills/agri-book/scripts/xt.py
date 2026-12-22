import re,sys
from lxml import etree as ET
def load(n,sid='u2cf'): return ET.parse('x%s/Stories/Story_%s.xml'%(n,sid)).getroot().find('Story')
DROP=re.compile(r' (GradientFill\w+|GradientStroke\w+|LocalDisplaySetting|OverriddenPageItemProps|LastUpdatedInterfaceChangeCount|ContentType="Unassigned"|TargetInterfaceChangeCount|HorizontalLayoutConstraints|VerticalLayoutConstraints|ParentInterfaceChangeCount|AllowOverrides|StoryTitle|Locked|Visible|AppliedObjectStyle)="[^"]*"')
def pr(e,mx=6000):
    s=ET.tostring(e).decode(); s=DROP.sub('',s); s=re.sub(r'<(TextWrapPreference|FrameFittingOption|TimingSetting|InCopyExportOption|ObjectExportOption).*?(</\1>|/>)','',s,flags=re.S); s=re.sub(r'\s*\n\s*','\n',s); print(s[:mx]); print('-----',len(s))
