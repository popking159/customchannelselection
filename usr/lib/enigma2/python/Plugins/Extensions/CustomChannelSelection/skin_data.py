# skin_data.py

CSS_SKINS_XML = """
<skin>
    <!-- STYLE 1: SIMPLE -->
  <screen name="CustomChannelSelection_Simple_1" position="0,0" size="1920,1080" backgroundColor="transparent" flags="wfNoBorder">
  <eLabel position="20,10" size="605,1060" backgroundColor="#FF000000" zPosition="-1" cornerRadius="15" />
  <widget name="channel_list" position="30,17" size="580,950" backgroundColor="#FF000000" backgroundColorSelected="#FF000000" scrollbarMode="showNever" transparent="1" />
  <widget name="scrollbar_track" position="614,17" size="6,950" backgroundColor="#1A222C" zPosition="2" cornerRadius="3" />
  <widget name="scrollbar_thumb" position="614,17" size="6,100" backgroundColor="#43A047" zPosition="3" cornerRadius="3" transparent="0" />
  <!-- Left Panel Buttons (Right panel 100% untouched) -->
  <widget name="key_red" position="30,978" size="138,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="30,1012" size="138,4" backgroundColor="red" cornerRadius="2" />
  <widget name="key_green" position="178,978" size="138,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="178,1012" size="138,4" backgroundColor="green" cornerRadius="2" />
  <widget name="key_yellow" position="326,978" size="140,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="326,1012" size="140,4" backgroundColor="yellow" cornerRadius="2" />
  <widget name="key_blue" position="476,978" size="134,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="476,1012" size="134,4" backgroundColor="blue" cornerRadius="2" />
  <widget name="key_menu" position="30,1024" size="185,32" font="Regular;18" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
  <widget name="key_info" position="225,1024" size="185,32" font="Regular;18" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
  <widget name="version_label" position="420,1024" size="190,32" font="Regular;18" halign="center" valign="center" foregroundColor="#a0a0a0" backgroundColor="#1A222C" cornerRadius="6" />
  <!-- Right Information Panel -->
  <widget name="right_panel" position="635,10" size="1265,1060" backgroundColor="#232C39" zPosition="-1" cornerRadius="15" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="0" position="660,35" size="400,230" zPosition="0" cornerRadius="15" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="1" position="660,295" size="400,230" zPosition="0" cornerRadius="15" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="2" position="660,555" size="400,230" zPosition="0" cornerRadius="15" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="3" position="660,815" size="400,230" zPosition="0" cornerRadius="15" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssInfoEvents" nexts="0" position="1070,35" size="800,230" font="Regular;23" backgroundColor="#232C39" zPosition="5" />
  <widget source="ServiceEvent" render="CssInfoEvents" nexts="1" position="1070,295" size="800,230" font="Regular;23" backgroundColor="#232C39" zPosition="5" />
  <widget source="ServiceEvent" render="CssInfoEvents" nexts="2" position="1070,555" size="800,230" font="Regular;23" backgroundColor="#232C39" zPosition="5" />
  <widget source="ServiceEvent" render="CssInfoEvents" nexts="3" position="1070,815" size="800,230" font="Regular;23" backgroundColor="#232C39" zPosition="5" />
  <widget source="ServiceEvent" render="CssStar" nexts="0" position="1666,42" size="200,20" zPosition="22" alphatest="blend" />
  <widget source="ServiceEvent" render="CssStar" nexts="1" position="1666,302" size="200,20" zPosition="22" alphatest="blend" />
  <widget source="ServiceEvent" render="CssStar" nexts="2" position="1666,562" size="200,20" zPosition="22" alphatest="blend" />
  <widget source="ServiceEvent" render="CssStar" nexts="3" position="1666,822" size="200,20" zPosition="22" alphatest="blend" />
  <widget source="ServiceEvent" render="CssParental" nexts="0" position="1806,72" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssParental" nexts="1" position="1806,332" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssParental" nexts="2" position="1806,592" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssParental" nexts="3" position="1806,852" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
</screen>

<screen name="CustomChannelSelection_Simple_2" position="0,0" size="1920,1080" backgroundColor="transparent" flags="wfNoBorder">
  <eLabel position="20,10" size="605,1060" backgroundColor="transparent" zPosition="-1" cornerRadius="15" />
  <widget name="channel_list" position="30,17" size="580,950" backgroundColor="transparent" backgroundColorSelected="#FF000000" scrollbarMode="showNever" transparent="1" />
  <widget name="scrollbar_track" position="614,17" size="6,950" backgroundColor="#1A222C" zPosition="2" cornerRadius="3" />
  <widget name="scrollbar_thumb" position="614,17" size="6,100" backgroundColor="#43A047" zPosition="3" cornerRadius="3" transparent="0" />
  <!-- Left Panel Buttons (Right panel 100% untouched) -->
  <widget name="key_red" position="30,978" size="138,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="30,1012" size="138,4" backgroundColor="red" cornerRadius="2" />
  <widget name="key_green" position="178,978" size="138,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="178,1012" size="138,4" backgroundColor="green" cornerRadius="2" />
  <widget name="key_yellow" position="326,978" size="140,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="326,1012" size="140,4" backgroundColor="yellow" cornerRadius="2" />
  <widget name="key_blue" position="476,978" size="134,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="476,1012" size="134,4" backgroundColor="blue" cornerRadius="2" />
  <widget name="key_menu" position="30,1024" size="185,32" font="Regular;18" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
  <widget name="key_info" position="225,1024" size="185,32" font="Regular;18" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
  <widget name="version_label" position="420,1024" size="190,32" font="Regular;18" halign="center" valign="center" foregroundColor="#a0a0a0" backgroundColor="#1A222C" cornerRadius="6" />
  <!-- Right Information Panel -->
  <widget name="right_panel" position="635,10" size="1265,1060" backgroundColor="#232c39" zPosition="-1" cornerRadius="15" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="0" position="1490,30" size="400,230" zPosition="0" cornerRadius="15" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssLogo" nexts="0" position="1544,265" size="300,150" zPosition="95" alphatest="blend" />
  <widget source="ServiceEvent" render="CssPoster" nexts="0" position="1428,426" size="420,630" cornerRadius="20" zPosition="1" />
  <widget source="ServiceEvent" render="CssStar" nexts="0" position="1264,39" size="200,20" zPosition="22" alphatest="blend" />
  <widget source="ServiceEvent" render="CssInfoEvents" position="660,30" size="810,300" font="Regular;24" zPosition="5" backgroundColor="#232c39" />
  <widget source="ServiceEvent" render="CssParental" nexts="0" position="1428,369" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssCast" cast="0" position="660,380" size="85,128" zPosition="20" cornerRadius="14" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="0" display="name" position="760,410" size="300,30" font="Regular;28" foregroundColor="white" backgroundColor="#232c39" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="0" display="character" position="780,450" size="280,26" font="Regular;24" foregroundColor="#bbbbbb" backgroundColor="#232c39" />
  <widget source="ServiceEvent" render="CssCast" cast="1" position="660,520" size="85,128" zPosition="20" cornerRadius="14" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="1" display="name" position="760,550" size="300,30" font="Regular;28" foregroundColor="white" backgroundColor="#232c39" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="1" display="character" position="780,590" size="280,26" font="Regular;24" foregroundColor="#bbbbbb" backgroundColor="#232c39" />
  <widget source="ServiceEvent" render="CssCast" cast="2" position="660,660" size="85,128" zPosition="20" cornerRadius="14" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="2" display="name" position="760,690" size="300,30" font="Regular;28" foregroundColor="white" backgroundColor="#232c39" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="2" display="character" position="780,730" size="280,26" font="Regular;24" foregroundColor="#bbbbbb" backgroundColor="#232c39" />
  <widget source="ServiceEvent" render="CssCast" cast="3" position="660,800" size="85,128" zPosition="20" cornerRadius="14" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="3" display="name" position="760,830" size="300,30" font="Regular;28" foregroundColor="white" backgroundColor="#232c39" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="3" display="character" position="780,870" size="280,26" font="Regular;24" foregroundColor="#bbbbbb" backgroundColor="#232c39" />
  <widget source="ServiceEvent" render="CssCast" cast="4" position="660,940" size="85,128" zPosition="20" cornerRadius="14" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="4" display="name" position="760,970" size="300,30" font="Regular;28" foregroundColor="white" backgroundColor="#232c39" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="4" display="character" position="780,1010" size="280,26" font="Regular;24" foregroundColor="#bbbbbb" backgroundColor="#232c39" />
</screen>

<screen name="CustomChannelSelection_Simple_3" position="0,0" size="1920,1080" backgroundColor="transparent" flags="wfNoBorder">
  <eLabel position="20,10" size="605,1060" backgroundColor="transparent" zPosition="-1" cornerRadius="15" />
  <widget name="channel_list" position="30,17" size="580,950" backgroundColor="transparent" backgroundColorSelected="#FF000000" scrollbarMode="showNever" transparent="1" />
  <widget name="scrollbar_track" position="614,17" size="6,950" backgroundColor="#1A222C" zPosition="2" cornerRadius="3" />
  <widget name="scrollbar_thumb" position="614,17" size="6,100" backgroundColor="#43A047" zPosition="3" cornerRadius="3" transparent="0" />
  <!-- Left Panel Buttons (Right panel 100% untouched) -->
  <widget name="key_red" position="30,978" size="138,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="30,1012" size="138,4" backgroundColor="red" cornerRadius="2" />
  <widget name="key_green" position="178,978" size="138,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="178,1012" size="138,4" backgroundColor="green" cornerRadius="2" />
  <widget name="key_yellow" position="326,978" size="140,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="326,1012" size="140,4" backgroundColor="yellow" cornerRadius="2" />
  <widget name="key_blue" position="476,978" size="134,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="476,1012" size="134,4" backgroundColor="blue" cornerRadius="2" />
  <widget name="key_menu" position="30,1024" size="185,32" font="Regular;18" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
  <widget name="key_info" position="225,1024" size="185,32" font="Regular;18" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
  <widget name="version_label" position="420,1024" size="190,32" font="Regular;18" halign="center" valign="center" foregroundColor="#a0a0a0" backgroundColor="#1A222C" cornerRadius="6" />
  <!-- Right Information Panel -->
  <widget name="right_panel" position="635,10" size="1265,1060" backgroundColor="#232c39" zPosition="-1" cornerRadius="15" />
  <widget source="ServiceEvent" render="CssPoster" nexts="0" position="654,25" size="200,300" cornerRadius="20" zPosition="1" />
  <widget source="ServiceEvent" render="CssStar" position="654,330" size="200,20" transparent="1" zPosition="22" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="poster_right" position="864,25" size="630,300" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="poster_bottom" position="654,370" size="840,300" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssBackdrop" display="prime" nexts="0" position="654,725" size="300,150" zPosition="1" cornerRadius="20" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="prime" nexts="0" position="654,880" size="300,170" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssBackdrop" display="prime" nexts="1" position="960,725" size="300,150" zPosition="1" cornerRadius="20" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="prime" nexts="1" position="960,880" size="300,170" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssLogo" nexts="0" position="1552,25" size="280,140" zPosition="95" alphatest="blend" />
  <widget source="ServiceEvent" render="CssCast" cast="0" position="1642,180" size="100,150" zPosition="20" cornerRadius="14" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="0" display="name" position="1542,335" size="300,30" font="Regular;28" halign="center" foregroundColor="white" backgroundColor="#232c39" zPosition="9" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="0" display="character" position="1542,370" size="300,26" font="Regular;24" halign="center" foregroundColor="#bbbbbb" backgroundColor="#232c39" zPosition="8" />
  <widget source="ServiceEvent" render="CssCast" cast="1" position="1642,405" size="100,150" zPosition="20" cornerRadius="14" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="1" display="name" position="1542,560" size="300,30" font="Regular;28" halign="center" foregroundColor="white" backgroundColor="#232c39" zPosition="9" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="1" display="character" position="1542,595" size="300,26" font="Regular;24" halign="center" foregroundColor="#bbbbbb" backgroundColor="#232c39" zPosition="8" />
  <widget source="ServiceEvent" render="CssCast" cast="2" position="1642,630" size="100,150" zPosition="20" cornerRadius="14" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="2" display="name" position="1542,785" size="300,30" font="Regular;28" halign="center" foregroundColor="white" backgroundColor="#232c39" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="2" display="character" position="1542,820" size="300,26" font="Regular;24" halign="center" foregroundColor="#bbbbbb" backgroundColor="#232c39" />
  <widget source="ServiceEvent" render="CssCast" cast="3" position="1642,850" size="100,150" zPosition="20" cornerRadius="14" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="3" display="name" position="1542,1005" size="300,30" font="Regular;28" halign="center" foregroundColor="white" backgroundColor="#232c39" />
  <widget source="ServiceEvent" render="CssCastInfo" cast="3" display="character" position="1542,1040" size="300,26" font="Regular;24" halign="center" foregroundColor="#bbbbbb" backgroundColor="#232c39" />
  <!-- Start company logo -->
  <widget render="CssCompany" source="ServiceEvent" company="0" position="1320,735" size="150,50" zPosition="5" transparent="1" alphatest="blend" />
  <widget render="CssCompany" source="ServiceEvent" company="1" position="1320,790" size="150,50" zPosition="5" transparent="1" alphatest="blend" />
  <widget render="CssCompany" source="ServiceEvent" company="2" position="1320,845" size="150,50" zPosition="5" transparent="1" alphatest="blend" />
  <eLabel name="" position="1310,725" size="170,345" zPosition="1" cornerRadius="20" backgroundColor="#f0f0f0" />
  <!-- End company logo -->
</screen>

<screen name="CustomChannelSelection_Simple_4" position="0,0" size="1920,1080" backgroundColor="transparent" flags="wfNoBorder">
  <eLabel position="20,10" size="605,1060" backgroundColor="transparent" zPosition="-1" cornerRadius="15" />
  <widget name="channel_list" position="30,17" size="580,950" backgroundColor="transparent" backgroundColorSelected="#FF000000" scrollbarMode="showNever" transparent="1" />
  <widget name="scrollbar_track" position="614,17" size="6,950" backgroundColor="#1A222C" zPosition="2" cornerRadius="3" />
  <widget name="scrollbar_thumb" position="614,17" size="6,100" backgroundColor="#43A047" zPosition="3" cornerRadius="3" transparent="0" />
  <!-- Left Panel Buttons (Right panel 100% untouched) -->
  <widget name="key_red" position="30,978" size="138,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="30,1012" size="138,4" backgroundColor="red" cornerRadius="2" />
  <widget name="key_green" position="178,978" size="138,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="178,1012" size="138,4" backgroundColor="green" cornerRadius="2" />
  <widget name="key_yellow" position="326,978" size="140,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="326,1012" size="140,4" backgroundColor="yellow" cornerRadius="2" />
  <widget name="key_blue" position="476,978" size="134,32" font="Regular;19" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="476,1012" size="134,4" backgroundColor="blue" cornerRadius="2" />
  <widget name="key_menu" position="30,1024" size="185,32" font="Regular;18" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
  <widget name="key_info" position="225,1024" size="185,32" font="Regular;18" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
  <widget name="version_label" position="420,1024" size="190,32" font="Regular;18" halign="center" valign="center" foregroundColor="#a0a0a0" backgroundColor="#1A222C" cornerRadius="6" />
  <!-- Right Information Panel -->
  <widget name="right_panel" position="635,10" size="1265,1060" backgroundColor="#232c39" zPosition="-1" cornerRadius="15" />
  <widget source="ServiceEvent" render="CssPoster" nexts="0" position="654,25" size="200,300" cornerRadius="20" zPosition="1" />
  <widget source="ServiceEvent" render="CssStar" position="654,330" size="200,20" transparent="1" zPosition="22" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="poster_right" position="864,25" size="620,300" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="poster_bottom" position="654,370" size="820,300" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssBackdrop" display="prime" nexts="0" position="1590,170" size="300,168" zPosition="1" cornerRadius="20" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="prime" nexts="0" position="1590,340" size="300,160" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssBackdrop" display="prime" nexts="1" position="1590,500" size="300,168" zPosition="1" cornerRadius="20" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="prime" nexts="1" position="1590,670" size="300,168" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssLogo" nexts="0" position="1600,25" size="280,140" zPosition="95" alphatest="blend" />
  <widget source="ServiceEvent" render="CssBackdrop" display="normal" nexts="0" position="645,844" size="300,168" zPosition="1" cornerRadius="20" />
  <widget source="ServiceEvent" render="CssBackdrop" display="normal" nexts="1" position="960,844" size="300,168" zPosition="1" cornerRadius="20" />
  <widget source="ServiceEvent" render="CssBackdrop" display="normal" nexts="2" position="1275,844" size="300,168" zPosition="1" cornerRadius="20" />
  <widget source="ServiceEvent" render="CssBackdrop" display="normal" nexts="3" position="1590,844" size="300,168" zPosition="1" cornerRadius="20" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="title" nexts="0" position="645,1012" size="300,50" font="Regular;22" halign="center" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="title" nexts="1" position="960,1012" size="300,50" font="Regular;22" halign="center" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="title" nexts="2" position="1275,1012" size="300,50" font="Regular;22" halign="center" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="title" nexts="3" position="1590,1012" size="300,50" font="Regular;22" halign="center" zPosition="5" backgroundColor="#232c39" transparent="1" />
</screen>

    <!-- STYLE 2: VERTICAL -->
  <screen name="CustomChannelSelection_Vertical_1" position="0,0" size="1920,1080" backgroundColor="transparent" flags="wfNoBorder">
  <eLabel position="20,10" size="215,1060" backgroundColor="#FF000000" zPosition="-1" cornerRadius="15" />
  <widget name="channel_list" position="30,15" size="190,950" backgroundColor="#FF000000" backgroundColorSelected="#FF000000" scrollbarMode="showNever" transparent="1" />
  <widget name="scrollbar_track" position="224,15" size="6,950" backgroundColor="#1A222C" zPosition="2" cornerRadius="3" />
  <widget name="scrollbar_thumb" position="224,15" size="6,100" backgroundColor="#43A047" zPosition="3" cornerRadius="3" transparent="0" />
  <!-- Left Panel Buttons -->
  <widget name="key_red" position="25,972" size="98,24" font="Regular;15" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="25,998" size="98,3" backgroundColor="red" cornerRadius="2" />
  <widget name="key_green" position="130,972" size="98,24" font="Regular;15" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="130,998" size="98,3" backgroundColor="green" cornerRadius="2" />
  <widget name="key_yellow" position="25,1005" size="98,24" font="Regular;15" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="25,1031" size="98,3" backgroundColor="yellow" cornerRadius="2" />
  <widget name="key_blue" position="130,1005" size="98,24" font="Regular;15" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="130,1031" size="98,3" backgroundColor="blue" cornerRadius="2" />
  <widget name="key_menu" position="25,1038" size="98,22" font="Regular;14" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="4" />
  <widget name="key_info" position="130,1038" size="98,22" font="Regular;14" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="4" />
  <!-- Right Information Panel -->
  <widget name="right_panel" position="245,10" size="1655,1060" backgroundColor="#232C39" zPosition="-1" cornerRadius="15" />
  <widget source="ServiceEvent" render="CssLogo" nexts="0" position="294,75" size="300,150" zPosition="95" alphatest="blend" />
  <widget source="ServiceEvent" render="CssLogo" nexts="1" position="294,335" size="300,150" zPosition="95" alphatest="blend" />
  <widget source="ServiceEvent" render="CssLogo" nexts="2" position="294,595" size="300,150" zPosition="95" alphatest="blend" />
  <widget source="ServiceEvent" render="CssLogo" nexts="3" position="294,855" size="300,150" zPosition="95" alphatest="blend" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="0" position="660,35" size="400,230" zPosition="0" cornerRadius="15" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="1" position="660,295" size="400,230" zPosition="0" cornerRadius="15" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="2" position="660,555" size="400,230" zPosition="0" cornerRadius="15" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="3" position="660,815" size="400,230" zPosition="0" cornerRadius="15" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssInfoEvents" nexts="0" position="1070,35" size="800,230" font="Regular;23" backgroundColor="#232C39" zPosition="5" />
  <widget source="ServiceEvent" render="CssInfoEvents" nexts="1" position="1070,295" size="800,230" font="Regular;23" backgroundColor="#232C39" zPosition="5" />
  <widget source="ServiceEvent" render="CssInfoEvents" nexts="2" position="1070,555" size="800,230" font="Regular;23" backgroundColor="#232C39" zPosition="5" />
  <widget source="ServiceEvent" render="CssInfoEvents" nexts="3" position="1070,815" size="800,230" font="Regular;23" backgroundColor="#232C39" zPosition="5" />
  <widget source="ServiceEvent" render="CssStar" nexts="0" position="1666,42" size="200,20" zPosition="22" alphatest="blend" />
  <widget source="ServiceEvent" render="CssStar" nexts="1" position="1666,302" size="200,20" zPosition="22" alphatest="blend" />
  <widget source="ServiceEvent" render="CssStar" nexts="2" position="1666,562" size="200,20" zPosition="22" alphatest="blend" />
  <widget source="ServiceEvent" render="CssStar" nexts="3" position="1666,822" size="200,20" zPosition="22" alphatest="blend" />
  <widget source="ServiceEvent" render="CssParental" nexts="0" position="1806,72" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssParental" nexts="1" position="1806,332" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssParental" nexts="2" position="1806,592" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssParental" nexts="3" position="1806,852" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
</screen>

<screen name="CustomChannelSelection_Vertical_2" position="0,0" size="1920,1080" backgroundColor="transparent" flags="wfNoBorder">
  <eLabel position="20,10" size="215,1060" backgroundColor="#FF000000" zPosition="-1" cornerRadius="15" />
  <widget name="channel_list" position="30,15" size="190,950" backgroundColor="#FF000000" backgroundColorSelected="#FF000000" scrollbarMode="showNever" transparent="1" />
  <widget name="scrollbar_track" position="224,15" size="6,950" backgroundColor="#1A222C" zPosition="2" cornerRadius="3" />
  <widget name="scrollbar_thumb" position="224,15" size="6,100" backgroundColor="#43A047" zPosition="3" cornerRadius="3" transparent="0" />
  <!-- Left Panel Buttons -->
  <widget name="key_red" position="25,972" size="98,24" font="Regular;15" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="25,998" size="98,3" backgroundColor="red" cornerRadius="2" />
  <widget name="key_green" position="130,972" size="98,24" font="Regular;15" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="130,998" size="98,3" backgroundColor="green" cornerRadius="2" />
  <widget name="key_yellow" position="25,1005" size="98,24" font="Regular;15" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="25,1031" size="98,3" backgroundColor="yellow" cornerRadius="2" />
  <widget name="key_blue" position="130,1005" size="98,24" font="Regular;15" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="130,1031" size="98,3" backgroundColor="blue" cornerRadius="2" />
  <widget name="key_menu" position="25,1038" size="98,22" font="Regular;14" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="4" />
  <widget name="key_info" position="130,1038" size="98,22" font="Regular;14" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="4" />
  <!-- Right Information Panel -->
  <widget name="right_panel" position="245,10" size="1655,1060" backgroundColor="#232C39" zPosition="-1" cornerRadius="15" />
  <widget source="ServiceEvent" render="CssLogo" nexts="0" position="1365,454" size="300,150" zPosition="95" alphatest="blend" />
  <widget source="ServiceEvent" render="CssPoster" nexts="0" position="265,30" size="200,300" cornerRadius="20" zPosition="1" />
  <widget source="ServiceEvent" render="CssStar" position="265,334" size="200,20" zPosition="22" alphatest="blend" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="poster_right" position="485,30" size="630,300" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssParental" position="1149,391" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="0" position="1142,30" size="746,420" zPosition="2" cornerRadius="20" />
  <eLabel name="" position="255,610" size="1620,430" backgroundColor="#21262e" zPosition="1" cornerRadius="20" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="1" position="275,627" size="380,214" zPosition="2" cornerRadius="20" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="normal" nexts="1" position="315,850" size="300,170" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="2" position="675,627" size="380,214" zPosition="2" cornerRadius="20" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="normal" nexts="2" position="715,850" size="300,170" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="3" position="1075,627" size="380,214" zPosition="2" cornerRadius="20" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="normal" nexts="3" position="1115,850" size="300,170" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="4" position="1475,627" size="380,214" zPosition="2" cornerRadius="20" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="normal" nexts="4" position="1515,850" size="300,170" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
</screen>

    <!-- STYLE 3: FULL GRID -->
<screen name="CustomChannelSelection_Grid" position="0,0" size="1920,1080" backgroundColor="transparent" flags="wfNoBorder">
        <widget name="channel_list" position="35,25" size="1840,980" backgroundColor="#FF000000" backgroundColorSelected="#FF000000" scrollbarMode="showNever" transparent="1" />
        <widget name="scrollbar_track" position="1885,25" size="6,980" backgroundColor="#1A222C" zPosition="2" cornerRadius="3" />
        <widget name="scrollbar_thumb" position="1885,25" size="6,100" backgroundColor="#43A047" zPosition="3" cornerRadius="3" transparent="0" />
        <!-- Bottom Buttons Bar -->
        <widget name="key_red" position="35,1020" size="160,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
        <eLabel position="35,1056" size="160,4" backgroundColor="red" cornerRadius="2" />
        <widget name="key_green" position="210,1020" size="160,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
        <eLabel position="210,1056" size="160,4" backgroundColor="green" cornerRadius="2" />
        <widget name="key_yellow" position="385,1020" size="170,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
        <eLabel position="385,1056" size="170,4" backgroundColor="yellow" cornerRadius="2" />
        <widget name="key_blue" position="570,1020" size="160,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
        <eLabel position="570,1056" size="160,4" backgroundColor="blue" cornerRadius="2" />
        <widget name="key_menu" position="745,1020" size="180,34" font="Regular;19" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
        <widget name="key_info" position="940,1020" size="180,34" font="Regular;19" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
        <widget name="version_label" position="1695,1020" size="180,34" font="Regular;19" halign="right" valign="center" foregroundColor="#a0a0a0" transparent="1" />
</screen>

    <!-- STYLE 4: HORIZONTAL CAROUSEL -->
    <screen name="CustomChannelSelection_Horizontal" position="0,0" size="1920,1080" backgroundColor="transparent" flags="wfNoBorder">
        <!-- Top Buttons Bar -->
        <widget name="key_red" position="30,665" size="150,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
        <eLabel position="30,701" size="150,4" backgroundColor="red" cornerRadius="2" />
        <widget name="key_green" position="195,665" size="150,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
        <eLabel position="195,701" size="150,4" backgroundColor="green" cornerRadius="2" />
        <widget name="key_yellow" position="360,665" size="160,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
        <eLabel position="360,701" size="160,4" backgroundColor="yellow" cornerRadius="2" />
        <widget name="key_blue" position="535,665" size="150,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
        <eLabel position="535,701" size="150,4" backgroundColor="blue" cornerRadius="2" />
        <widget name="key_menu" position="700,665" size="170,34" font="Regular;19" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
        <widget name="key_info" position="885,665" size="170,34" font="Regular;19" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
        <widget name="version_label" position="1710,665" size="180,34" font="Regular;19" halign="right" valign="center" foregroundColor="#a0a0a0" transparent="1" />
        <widget name="channel_list" position="30,720" size="1860,320" backgroundColor="#FF000000" backgroundColorSelected="#FF000000" scrollbarMode="showNever" transparent="1" />
        <widget name="scrollbar_track" position="30,1050" size="1860,6" backgroundColor="#1A222C" zPosition="2" cornerRadius="3" />
        <widget name="scrollbar_thumb" position="30,1050" size="120,6" backgroundColor="#43A047" zPosition="3" cornerRadius="3" transparent="0" />
    </screen>
</skin>
"""

# --- CSS Event Info Skins ---

css_event_info_1 = """
    <screen name="CssEventInfoScreen_1" position="center,center" size="1200,800" title="Event Info Style 1" flags="wfNoBorder" backgroundColor="#232c39">
            <!-- Paste your Style 1 XML layout here -->
            <widget source="ServiceEvent" render="CssStar" position="73,523" size="200,20" zPosition="22" alphatest="blend" />
            <widget source="ServiceEvent" render="CssBackdrop" nexts="0" position="386,449" size="400,230" zPosition="0" cornerRadius="15" transparent="1" alphatest="blend" />
            <widget source="ServiceEvent" render="CssLogo" nexts="0" position="855,552" size="300,150" zPosition="95" alphatest="blend" />
            <widget source="ServiceEvent" render="CssInfoEvents" display="poster_right" position="377,118" size="630,300" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />

            <widget source="ServiceEvent" render="CssPoster" nexts="0" position="38,59" size="300,450" zPosition="1" cornerRadius="10" />

            <widget source="ServiceEvent" render="CssInfoEvents" display="title" nexts="0" position="370,40" size="790,50" font="Regular;34" halign="left" valign="center" foregroundColor="#FFD700" backgroundColor="#232c39" transparent="1" zPosition="5" />

            <widget name="key_red" position="200,720" size="200,40" font="Regular;26" halign="center" valign="center" backgroundColor="#232c39" transparent="1" zPosition="2" />
            <eLabel position="200,770" size="200,5" backgroundColor="red" cornerRadius="2" zPosition="2" />
            <widget name="key_green" position="500,720" size="400,40" font="Regular;26" halign="center" valign="center" backgroundColor="#232c39" transparent="1" zPosition="2" />
            <eLabel position="500,770" size="400,5" backgroundColor="green" cornerRadius="2" zPosition="2" />
        </screen>
"""

css_event_info_2 = """
    <screen name="CssEventInfoScreen_2" position="55,280" size="955,460" title="Event Info Style 2" flags="wfNoBorder" backgroundColor="transparent">
  <eLabel name="" position="0, 0" size="955,460" backgroundColor="#232c39" cornerRadius="10" />
  <widget source="ServiceEvent" render="CssPoster" nexts="0" position="5,5" size="300,450" zPosition="1" cornerRadius="10" />
  <widget source="ServiceEvent" render="CssInfoEvents" display="poster_right" position="318,12" size="630,300" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="ServiceEvent" render="CssParental" nexts="0" position="250,400" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssStar" position="15,426" size="200,20" zPosition="22" alphatest="blend" />
  <!-- Paste your completely different Style 2 XML layout here -->
  <widget name="key_red" position="310,410" size="200,40" font="Regular;26" halign="center" valign="center" backgroundColor="#232c39" transparent="1" zPosition="2" />
  <eLabel position="310,450" size="200,5" backgroundColor="red" cornerRadius="2" zPosition="2" />
  <widget name="key_green" position="550,410" size="400,40" font="Regular;26" halign="center" valign="center" backgroundColor="#232c39" transparent="1" zPosition="2" />
  <eLabel position="550,450" size="400,5" backgroundColor="green" cornerRadius="2" zPosition="2" />
</screen>
"""

css_event_info_3 = """
    <screen name="CssEventInfoScreen_3" position="116,486" size="604,341" title="Event Info Style 3" flags="wfNoBorder" backgroundColor="transparent">
  <eLabel name="" position="0, 0" size="604,341" backgroundColor="white" cornerRadius="10" zPosition="-5" />
  <eLabel name="" position="4,4" size="600,337" backgroundColor="#232c39" cornerRadius="10" zPosition="0" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="0" position="4,4" size="600,337" zPosition="1" cornerRadius="10" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssParental" nexts="0" position="548,284" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssStar" position="14,310" size="200,20" zPosition="22" alphatest="blend" />
  <!-- Paste your completely different Style 3 XML layout here -->
  <widget name="key_red" position="0,0" size="0,0" font="Regular;26" halign="center" valign="center" backgroundColor="#232c39" transparent="1" zPosition="2" />
  <eLabel position="0,0" size="0,0" backgroundColor="red" cornerRadius="2" zPosition="2" />
  <widget name="key_green" position="0,0" size="0,0" font="Regular;26" halign="center" valign="center" backgroundColor="#232c39" transparent="1" zPosition="2" />
  <eLabel position="0,0" size="0,0" backgroundColor="green" cornerRadius="2" zPosition="2" />
</screen>
"""

css_event_info_4 = """
    <screen name="CssEventInfoScreen_4" position="116,350" size="950,534" title="Event Info Style 4" flags="wfNoBorder" backgroundColor="transparent">
  <eLabel name="" position="0,0" size="950,534" backgroundColor="#232c39" cornerRadius="10" zPosition="0" />
  <widget source="ServiceEvent" render="CssBackdrop" nexts="0" position="0,0" size="950,534" zPosition="2" cornerRadius="10" />
  <widget source="ServiceEvent" render="CssPoster" nexts="0" position="10,10" size="200,300" zPosition="4" cornerRadius="10" />
  <eLabel name="" position="25,490" size="900,40" backgroundColor="#0e0e0d" cornerRadius="20" zPosition="5" />
  <widget source="ServiceEvent" render="CssParental" nexts="0" position="860,436" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
  <widget source="ServiceEvent" render="CssStar" position="10,315" size="200,20" zPosition="22" alphatest="blend" />
  <!-- Paste your completely different Style 3 XML layout here -->
  <widget name="key_red" position="74,490" size="200,40" font="Regular;26" halign="left" valign="center" backgroundColor="#232c39" transparent="1" zPosition="99" />
  <eLabel position="60,495" size="10,30" backgroundColor="red" cornerRadius="2" zPosition="99" />
  <widget name="key_green" position="314,490" size="300,40" font="Regular;26" halign="left" valign="center" backgroundColor="#232c39" transparent="1" zPosition="99" />
  <eLabel position="300,495" size="10,30" backgroundColor="green" cornerRadius="2" zPosition="99" />
</screen>
"""

CSSSetup_skin = """
<screen name="CustomChannelSelectionSetup" position="center,center" size="1200,800" title="Custom Channel Selection Setup v2.3.0" flags="wfNoBorder" backgroundColor="#232c39">
  <!-- Title Header Bar -->
  <widget name="title_label" position="30,15" size="1140,40" font="Regular;30" foregroundColor="#FF6D00" backgroundColor="#232c39" transparent="1" />
  <!-- Config widget -->
  <widget name="config" position="30,65" size="720,635" itemHeight="45" font="Regular;28" itemCornerRadius="8" itemCornerRadiusSelected="8" itemGradientSelected="#FF6D00,#FF6D00,#FF6D00,vertical" scrollbarMode="showOnDemand" scrollbarForegroundColor="#FF6D00" scrollbarBorderColor="#FF6D00" scrollbarWidth="10" scrollbarBorderWidth="1" scrollbarRadius="5" />
  <!-- Preview Image Widget on the right side -->
  <widget name="preview" position="780,180" size="380,214" alphatest="blend" backgroundColor="#232c39" zPosition="2" transparent="1" />
  <!-- Colored buttons & extra buttons -->
  <widget name="key_red" position="30,715" size="150,42" backgroundColor="#232c39" font="Regular;24" halign="center" valign="center" />
  <eLabel name="" position="30,760" size="150,5" backgroundColor="red" cornerRadius="2" />
  <widget name="key_green" position="195,715" size="150,42" backgroundColor="#232c39" font="Regular;24" halign="center" valign="center" />
  <eLabel name="" position="195,760" size="150,5" backgroundColor="green" cornerRadius="2" />
  <widget name="key_yellow" position="360,715" size="150,42" backgroundColor="#232c39" font="Regular;24" halign="center" valign="center" />
  <eLabel name="" position="360,760" size="150,5" backgroundColor="yellow" cornerRadius="2" />
  <widget name="key_blue" position="525,715" size="150,42" backgroundColor="#232c39" font="Regular;24" halign="center" valign="center" />
  <eLabel name="" position="525,760" size="150,5" backgroundColor="blue" cornerRadius="2" />
  <widget name="key_epg" position="690,715" size="120,42" font="Regular;22" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
  <widget name="key_info" position="825,715" size="120,42" font="Regular;22" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
  <widget name="key_menu" position="960,715" size="120,42" font="Regular;22" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
  <widget name="version" position="1085,715" size="95,42" font="Regular;22" halign="right" valign="center" foregroundColor="#a0a0a0" backgroundColor="#232c39" transparent="1" />
</screen>
"""

CSSAboutScreen_skin = """
    <screen name="CustomChannelSelectionAboutScreen" position="center,center" size="1200,800" title="About Custom Channel Selection v2.3.0" flags="wfNoBorder" backgroundColor="#232c39">
        <widget name="title_label" position="20,50" size="1160,60" font="Regular;40" halign="center" valign="center" foregroundColor="#FF6D00" backgroundColor="#232c39" transparent="1" />
        <widget name="author_label" position="20,130" size="1160,50" font="Regular;30" halign="center" valign="center" foregroundColor="#ffffff" backgroundColor="#232c39" transparent="1" />
        <widget name="desc_label" position="20,200" size="1160,80" font="Regular;24" halign="center" valign="center" foregroundColor="#a0a0a0" backgroundColor="#232c39" transparent="1" />

        <widget name="qr1_img" position="200,320" size="200,200" alphatest="blend" zPosition="1" backgroundColor="#232c39" transparent="1" />
        <widget name="qr1_label" position="200,530" size="200,40" font="Regular;24" halign="center" valign="center" foregroundColor="#ffffff" backgroundColor="#232c39" transparent="1" />

        <widget name="qr2_img" position="500,320" size="200,200" alphatest="blend" zPosition="1" backgroundColor="#232c39" transparent="1" />
        <widget name="qr2_label" position="500,530" size="200,40" font="Regular;24" halign="center" valign="center" foregroundColor="#ffffff" backgroundColor="#232c39" transparent="1" />

        <widget name="qr3_img" position="800,320" size="200,200" alphatest="blend" zPosition="1" backgroundColor="#232c39" transparent="1" />
        <widget name="qr3_label" position="800,530" size="200,40" font="Regular;24" halign="center" valign="center" foregroundColor="#ffffff" backgroundColor="#232c39" transparent="1" />

        <widget name="key_red" position="500,710" size="200,60" font="Regular;26" halign="center" valign="center" backgroundColor="#232c39" transparent="1" />
        <eLabel position="500,770" size="200,10" backgroundColor="red" cornerRadius="5" />
    </screen>
"""

CustomZapOverlay_skin = """
  <screen name="CustomZapOverlay" position="center,center" size="300,150" flags="wfNoBorder" backgroundColor="transparent" zPosition="100">
      <widget name="number" position="0,0" size="300,150" font="Regular;100" halign="center" valign="center" foregroundColor="#E0E0E0" backgroundColor="transparent" transparent="1" />
  </screen>
"""

CustomBouquetSelectionScreen_skin = """
  <screen name="CustomBouquetSelectionScreen" position="20,25" size="740,1030" flags="wfNoBorder" backgroundColor="transparent">
      <widget name="list" position="20,20" size="700,990" scrollbarMode="showNever" transparent="1" backgroundColor="transparent" backgroundColorSelected="transparent" />
  </screen>
"""

EPGInfoScreen_1_skin = """
<screen name="EPGInfoScreen_1" position="0,0" size="1920,1080" backgroundColor="transparent" flags="wfNoBorder">
  <widget name="left_panel" position="35,10" size="977,1060" backgroundColor="transparent" zPosition="-1" cornerRadius="15" />
  <widget name="channel_name" position="50,30" size="750,55" font="Regular;32" halign="left" valign="center" foregroundColor="white" backgroundColor="transparent" transparent="1" />
  <widget name="version_label" position="800,30" size="190,55" font="Regular;22" halign="right" valign="center" foregroundColor="#a0a0a0" backgroundColor="transparent" transparent="1" />
  <widget name="epg_list" position="50,95" size="950,865" itemHeight="120" scrollbarMode="showNever" transparent="1" backgroundColor="transparent" backgroundColorSelected="transparent" />

  <!-- Bottom button bar inside left panel (X=50..990) -->
  <widget name="key_red" position="50,978" size="145,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="50,1014" size="145,4" backgroundColor="red" cornerRadius="2" />
  <widget name="key_green" position="210,978" size="155,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="210,1014" size="155,4" backgroundColor="green" cornerRadius="2" />
  <widget name="key_yellow" position="380,978" size="145,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="380,1014" size="145,4" backgroundColor="yellow" cornerRadius="2" />
  <widget name="key_blue" position="540,978" size="145,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="540,1014" size="145,4" backgroundColor="blue" cornerRadius="2" />
  <widget name="key_menu" position="700,978" size="140,34" font="Regular;19" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
  <widget name="key_info" position="855,978" size="145,34" font="Regular;19" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />

  <!-- Right Information Panel - 100% UNTOUCHED -->
  <widget name="right_panel" position="1020,10" size="880,1060" backgroundColor="#232c39" zPosition="-1" cornerRadius="15" />
  <widget name="epg_title" position="1050,20" size="650,60" font="Regular;32" halign="left" valign="center" foregroundColor="#a0a0a0" backgroundColor="#232c39" transparent="1" />
  <widget source="global.CurrentTime" render="Label" position="1720,20" size="170,60" font="Regular;32" halign="right" valign="center" foregroundColor="#a0a0a0" backgroundColor="#232c39" transparent="1">
    <convert type="ClockToText">Default</convert>
  </widget>

  <widget source="Event" render="CssPoster" nexts="0" position="1678,230" size="200,300" cornerRadius="20" zPosition="1" alphatest="blend" />
  <widget source="Event" render="CssBackdrop" nexts="0" position="1030,418" size="604,340" zPosition="0" cornerRadius="15" transparent="1" alphatest="blend" />

  <widget source="Event" render="CssInfoEvents" display="poster_bottom" position="1030,764" size="860,300" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="Event" render="CssLogo" nexts="0" position="1668,110" size="220,110" zPosition="95" alphatest="blend" />
  <widget source="Event" render="CssStar" position="1678,536" size="200,20" transparent="1" zPosition="22" />
  <widget source="Event" render="CssInfoEvents" display="poster_right" position="1030,110" size="630,300" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
</screen>
"""

EPGInfoScreen_2_skin = """
<screen name="EPGInfoScreen_2" position="0,0" size="1920,1080" backgroundColor="transparent" flags="wfNoBorder">
  <widget name="left_panel" position="35,10" size="977,1060" backgroundColor="transparent" zPosition="-1" cornerRadius="15" />
  <widget name="channel_name" position="50,30" size="750,55" font="Regular;32" halign="left" valign="center" foregroundColor="white" backgroundColor="transparent" transparent="1" />
  <widget name="version_label" position="800,30" size="190,55" font="Regular;22" halign="right" valign="center" foregroundColor="#a0a0a0" backgroundColor="transparent" transparent="1" />
  <widget name="epg_list" position="50,95" size="950,865" itemHeight="120" scrollbarMode="showNever" transparent="1" backgroundColor="transparent" backgroundColorSelected="transparent" />

  <!-- Bottom button bar inside left panel (X=50..990) -->
  <widget name="key_red" position="50,978" size="145,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="50,1014" size="145,4" backgroundColor="red" cornerRadius="2" />
  <widget name="key_green" position="210,978" size="155,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="210,1014" size="155,4" backgroundColor="green" cornerRadius="2" />
  <widget name="key_yellow" position="380,978" size="145,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="380,1014" size="145,4" backgroundColor="yellow" cornerRadius="2" />
  <widget name="key_blue" position="540,978" size="145,34" font="Regular;20" halign="center" valign="center" backgroundColor="#1A222C" transparent="1" />
  <eLabel position="540,1014" size="145,4" backgroundColor="blue" cornerRadius="2" />
  <widget name="key_menu" position="700,978" size="140,34" font="Regular;19" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />
  <widget name="key_info" position="855,978" size="145,34" font="Regular;19" halign="center" valign="center" foregroundColor="#5BC0DE" backgroundColor="#1A222C" cornerRadius="6" />

  <!-- Right Information Panel - 100% UNTOUCHED -->
  <widget name="right_panel" position="1020,10" size="880,1060" backgroundColor="#232c39" zPosition="-1" cornerRadius="15" />
  <widget name="epg_title" position="1050,20" size="650,60" font="Regular;32" halign="left" valign="center" foregroundColor="#a0a0a0" backgroundColor="#232c39" transparent="1" />
  <widget source="global.CurrentTime" render="Label" position="1720,20" size="170,60" font="Regular;32" halign="right" valign="center" foregroundColor="#a0a0a0" backgroundColor="#232c39" transparent="1">
    <convert type="ClockToText">Default</convert>
  </widget>
  <widget source="Event" render="CssBackdrop" nexts="0" position="1030,98" size="860,480" zPosition="0" cornerRadius="15" transparent="1" alphatest="blend" />
  <widget source="Event" render="CssInfoEvents" display="poster_bottom" position="1030,764" size="860,300" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="Event" render="CssLogo" nexts="0" position="1590,590" size="300,150" zPosition="95" alphatest="blend" />
  <widget source="Event" render="CssStar" position="1685,548" size="200,20" transparent="1" zPosition="22" />
  <widget source="Event" render="CssInfoEvents" display="normal" nexts="0" position="1030,590" size="300,170" font="Regular;22" zPosition="5" backgroundColor="#232c39" transparent="1" />
  <widget source="Event" render="CssParental" nexts="0" position="1038,520" size="50,50" zPosition="99" transparent="1" alphatest="blend" />
</screen>
"""
