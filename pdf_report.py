from io import BytesIO
from flask import send_file
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from analyzer import metrics


def report(data):
    out = BytesIO()
    story = []
    ink, violet = "#192440", "#5942cc"
    def line(text, size=11, color=ink, bold=False):
        style = ParagraphStyle("section", fontName="Helvetica-Bold" if bold else "Helvetica",
                               fontSize=size, leading=size*1.36, textColor=HexColor(color),
                               spaceBefore=9 if bold else 3, spaceAfter=4, keepWithNext=bold)
        story.append(Paragraph(text,style))
    def title(text):
        line(text, 16, violet, True)
    def frame(c, doc):
        c.setFillColor(HexColor(ink))
        c.rect(0,780,596,63,fill=1,stroke=0)
        c.setFillColorRGB(1,1,1)
        c.setFont("Helvetica-Bold",17)
        c.drawString(46,804,"FitLens   /   Resume review")
        c.setFillColor(HexColor(violet))
        c.setFont("Helvetica",10)
        c.drawString(46,32,"Personal review    /    Keyword coverage is not a hiring prediction.")
        c.drawRightString(548,32,str(doc.page))
    title("Match overview")
    rows = [[name+" "+("N/A" if n is None else f"{n}%") for name,n in metrics(data)]]
    table = Table(rows,colWidths=[160,175,160],rowHeights=44)
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),HexColor("#edeaff")),
                              ("FONTNAME",(0,0),(-1,-1),"Helvetica-Bold"),
                              ("ALIGN",(0,0),(-1,-1),"CENTER"),("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
    story.extend([table,Spacer(1,7)])
    line("Skill match counts recognized job skills. Text similarity compares wording with TF-IDF. The checklist gives 20 points per detected item.",10)
    for label,key in [("Matched","matched"),("Missing from resume","missing"),("Other resume skills","extra")]:
        title(f"{label} ({len(data[key])})")
        line(", ".join(data[key]) or "None detected")
    title("ATS checklist")
    line("   /   ".join(k + (" - found" if v else " - review") for k,v in data["checks"].items()))
    title("Roles to explore")
    for role in data["roles"]:
        line(f'{role["name"]}  |  {role["score"]}% of sample skills found')
        line("Practice: " + (", ".join(role["gaps"]) or "Build a portfolio example."),10,violet)
    if not data["roles"]:
        line("No overlap with the available role profiles.")
    story.append(PageBreak())
    if len(data["comparison"]) > 1:
        title("Job comparison")
        for row in data["comparison"]:
            value = "N/A" if row["coverage"] is None else str(row["coverage"])+"%"
            line(f'Job {row["number"]}   /   {value}   /   {row["matched"]} of {row["count"]} skills found')
            line("Missing: " + (", ".join(row["gaps"]) or "None detected"), 10)
    if data["optional"]:
        line("Possibly optional: " + ", ".join(data["optional"]) + ". Check the wording in the original job description.")
    title("Resume edits")
    for i, tip in enumerate(data["tips"],1):
        line(f"{i}. {tip}")
    title("Learning roadmap")
    for i,(skill,task) in enumerate(data["plan"],1):
        line(f"{i:02}   /   {skill}",12,ink,True)
        line(task)
    if not data["plan"]:
        line("Review each listed responsibility and prepare a project example for it.")
    title("Before applying")
    line("Check the original requirements for optional skills. Verify every project claim and metric. Standalone keywords do not prove experience.")
    SimpleDocTemplate(out,pagesize=A4,title="FitLens review",leftMargin=44,rightMargin=44,
                      topMargin=82,bottomMargin=56).build(story,onFirstPage=frame,onLaterPages=frame)
    out.seek(0)
    return send_file(out,mimetype="application/pdf",as_attachment=True,download_name="FitLens-review.pdf")
