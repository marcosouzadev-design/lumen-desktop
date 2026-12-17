#!/usr/bin/env python3
"""Generate original Lumen Aurorae SVG assets into a staged image only."""
import pathlib,sys,xml.etree.ElementTree as ET
NS="http://www.w3.org/2000/svg"
ET.register_namespace("",NS)
def element(parent,tag,**attrs):
    return ET.SubElement(parent,f"{{{NS}}}{tag}",{k.replace("_","-"):str(v) for k,v in attrs.items()})
def svg(w,h):
    return ET.Element(f"{{{NS}}}svg",width=str(w),height=str(h),viewBox=f"0 0 {w} {h}")
def write(root,path):
    ET.ElementTree(root).write(path,encoding="utf-8",xml_declaration=True)
def generate(dest):
    dest.mkdir(parents=True,exist_ok=False)
    (dest/"metadata.desktop").write_text("[Desktop Entry]\nName=Lumen Fusion\nComment=Lumen window decoration\nComment[pt_BR]=Decoração de janelas Lumen\n",encoding="utf-8")
    (dest/"LumenFusionrc").write_text("""[General]
ActiveTextColor=238,245,246
InactiveTextColor=183,204,211
TitleAlignment=Left
TitleVerticalAlignment=Center
Animation=0
DecorationPosition=0
ButtonGroupHover=false

[Layout]
BorderLeft=4
BorderRight=4
BorderBottom=4
BorderTop=0
TitleEdgeTop=2
TitleEdgeBottom=2
TitleEdgeLeft=6
TitleEdgeRight=4
TitleEdgeTopMaximized=0
TitleEdgeBottomMaximized=0
TitleEdgeLeftMaximized=6
TitleEdgeRightMaximized=4
TitleBorderLeft=6
TitleBorderRight=6
TitleHeight=32
ButtonWidth=40
ButtonHeight=32
ButtonSpacing=2
ButtonMarginTop=0
ButtonMarginTopMaximized=0
PaddingLeft=0
PaddingRight=0
PaddingTop=0
PaddingBottom=0
""",encoding="utf-8")
    root=svg(120,120)
    # FrameSvg nine-slice elements, separate active and inactive colors.
    for i,(prefix,color) in enumerate((
        ("decoration","#173c4b"),("decoration-inactive","#263f50"),
        ("decoration-maximized","#173c4b"),("decoration-maximized-inactive","#263f50"))):
        x=(i%2)*60;y=(i//2)*60
        for suffix,dx,dy,w,h in (("topleft",0,0,4,4),("top",4,0,32,4),
            ("topright",36,0,4,4),("left",0,4,4,32),("center",4,4,32,32),
            ("right",36,4,4,32),("bottomleft",0,36,4,4),
            ("bottom",4,36,32,4),("bottomright",36,36,4,4)):
            element(root,"rect",id=f"{prefix}-{suffix}",x=x+dx,y=y+dy,width=w,height=h,fill=color)
    write(root,dest/"decoration.svg")
    # Button FrameSvg center includes a transparent rectangle to preserve the
    # full 40x32 logical hit area, plus an original high-contrast glyph.
    glyphs={
        "minimize":"M14 20h12",
        "maximize":"M14 10h12v12H14z",
        "restore":"M17 9h10v11h-3 M13 12h11v11H13z",
        "close":"M14 10l12 12 M26 10L14 22",
        "menu":"M13 11h14 M13 16h14 M13 21h14",
        "appmenu":"M13 11h14 M13 16h14 M13 21h14",
        "alldesktops":"M14 10h12v12H14z M17 13h6v6h-6z",
        "keepabove":"M14 17l6-6 6 6 M14 22l6-6 6 6",
        "keepbelow":"M14 10l6 6 6-6 M14 15l6 6 6-6",
        "shade":"M14 12h12 M14 20l6-6 6 6",
        "help":"M15 12c0-6 11-6 11 0 0 3-6 4-6 7 M20 23h.1",
    }
    for name,path in glyphs.items():
        root=svg(160,64)
        for i,prefix in enumerate(("active","hover","pressed","inactive","hover-inactive","pressed-inactive","deactivated","deactivated-inactive")):
            group=element(root,"g",id=f"{prefix}-center",transform=f"translate({(i%4)*40} {(i//4)*32})")
            # Transparent bounds are explicit; hovered close is red.
            color=("#b42336" if name=="close" else "#29586a") if "hover" in prefix else ("#842132" if name=="close" else "#102630") if "pressed" in prefix else "#173c4b"
            alpha=1 if "hover" in prefix or "pressed" in prefix else 0
            element(group,"rect",x=0,y=0,width=40,height=32,fill=color,fill_opacity=alpha)
            element(group,"path",d=path,fill="none",stroke="#a0b8c0" if "inactive" in prefix or "deactivated" in prefix else "#eef5f6",stroke_width=1.7,stroke_linecap="round",stroke_linejoin="round",opacity=0.45 if "deactivated" in prefix else 1)
        write(root,dest/f"{name}.svg")

if __name__=="__main__":
    root=pathlib.Path(sys.argv[1]).resolve(strict=True)
    assert root!=pathlib.Path("/") and (root/"Containerfile").is_file() and (root/"Containerfile.live").is_file()
    generate(root/"overlay/usr/share/aurorae/themes/LumenFusion")
    print("FUSION2_DECORATION_ASSETS=prepared; default selected by source overlay")
