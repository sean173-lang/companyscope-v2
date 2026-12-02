"""Create the editable Round 2 deck by reusing the Round 1 PowerPoint design.

Uses only the Python standard library and preserves the original Round 1 files.
"""

from __future__ import annotations

import copy
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "presentation/CompanyScope_Round1_Executive_Pitch.pptx"
OUTPUT = ROOT / "presentation/CompanyScope_Round2_Executive_Presentation.pptx"

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "xml": "http://www.w3.org/XML/1998/namespace",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
    "vt": "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes",
}
for prefix, uri in NS.items():
    ET.register_namespace(prefix if prefix not in {"rel", "ct", "vt"} else "", uri)

SLIDE_SOURCES = [1, 2, 4, 5, 6, 3, 7, 2, 5, 7]

SLIDES: list[dict[str, object]] = [
    {
        "label": "ROUND 2 · CONSULTING CAPSTONE",
        "notes": "0:00–0:35 | Open with the practical job: before a transaction, a lawyer needs a dependable first-pass view of the exact company and the records that may warrant deeper review. CompanyScope organizes public-source research and makes the evidence inspectable. It is a research aid, not an automated legal adviser. This presentation separates saved observations, synthetic checks and financial assumptions.",
        "text": {
            "CompanyScope": "CompanyScope",
            "Know the company.": "Research starts",
            "Trust the evidence.": "with evidence.",
            "Corporate intelligence for law firms": "Preliminary corporate due diligence · UK first",
            "REGISTER": "COMPANY",
            "SOURCES": "RECORDS",
            "REVIEW": "REVIEW",
            "EVIDENCE NETWORK": "HUMAN-IN-THE-LOOP RESEARCH",
        },
    },
    {
        "label": "THE BUSINESS PROBLEM",
        "notes": "0:35–1:45 | The target is a medium-sized UK commercial law firm with 50–250 employees, a segment hypothesis rather than validated market research. For preliminary company diligence, staff may move among the official register, filing history, governance records and web sources. They must check identity, dates, relevance and gaps before an item becomes useful. The business hypothesis is less navigation and clearer review preparation. We have not measured time saved or demand.",
        "text": {
            "The work beforethe work.": ("The work before", "the transaction."),
            "50–250": "50–250",
            "employee firm": "UK commercial law firm",
            "01": "01",
            "Find": "Identify",
            "Fragmented sources": "The right legal entity",
            "02": "02",
            "Assemble": "Assemble",
            "Manual synthesis": "Dated public records",
            "03": "03",
            "Check": "Review",
            "Uncertain evidence": "Evidence and gaps",
            "A search result is not a fact.": "A search result is a lead. A claim still needs review.",
        },
    },
    {
        "label": "USE CASE",
        "notes": "1:45–2:40 | Keep the initial task narrow: identify the exact registered company and prepare a first-pass public-source profile before an acquisition or significant commercial transaction. The user can inspect governance, filings, registered charges, insolvency observations, evidence and history. A lawyer remains responsible for context and legal judgment. Germany is a possible later market, not a demonstrated deployment; registry semantics, language and legal requirements would need separate validation.",
        "text": {
            "From company name toevidence-backed intelligence.": ("Start with one", "reviewable company."),
            "START HERE": "INITIAL USE CASE",
            "01  Corporate research": "01  UK company review",
            "Evidence-backedreports": ("Before a transaction", "with linked evidence"),
            "LATER OPPORTUNITIES": "FUTURE, AFTER UK VALIDATION",
            "02": "02",
            "Change monitoring": "Firm workflow fit",
            "03": "03",
            "Evidence conflictdetection": ("Germany market", "discovery"),
        },
    },
    {
        "label": "THE WORKING MVP",
        "notes": "2:40–3:15 | The original Round 1 n8n POC routed a one-use authorization through the same FastAPI research service; this working MVP runs research directly from React. The user selects the registered company, explicitly confirms research, and reviews a workspace-scoped report with governance, filings, risk, evidence inspection, history and Ask CompanyScope. This is the app workflow, not an n8n demonstration. Now move to the saved company profile for the live walkthrough.",
        "text": {
            "One engine. Two entry paths.": "A direct, reviewable workflow.",
            "Authenticated access · explicit entity selection · server-side credentials": "Explicit company selection · backend-held credentials · evidence for review",
            "Browser app": "Direct app",
            "React · Supabase Auth": "CompanyScope MVP",
            "n8n POC": "Company research",
            "Single-use research grant": "Explicit entity selection",
            "FastAPI": "FastAPI",
            "Companies House + Tavily": "Registry + web evidence",
            "GPT-4o-mini analysis": "One structured AI analysis",
            "Evidence checks": "Evidence and coverage checks",
            "Supabase": "Supabase",
            "Reports + dated snapshots": "Reports + snapshots",
            "Sources + findings": "Sources + findings",
            "Workspace isolation": "Authorized workspace access",
            "LangSmith": "Ask CompanyScope",
            "Traces · latency · failure categories": "Questions grounded in saved records",
            "Human reviewbefore legal reliance.": ("Human review", "before legal reliance."),
        },
    },
    {
        "label": "LIVE MVP DEMO · 3 MINUTES",
        "notes": "3:15–6:15 | Live MVP demo using the already saved Tesco PLC profile; do not initiate a new research run. (1) Overview (30 sec): establish company identity, latest report, freshness and limitations. (2) Governance and Filings (45 sec): show one officer and one recent filing with its official link. (3) Risk (35 sec): show a registered charge and explain that registration is not proof of unpaid debt. (4) Evidence (30 sec): open a claim/source in the inspector; distinguish quote presence from semantic support. (5) History and Ask CompanyScope (40 sec): show dated reports, ask ‘What has changed since the previous research?’ and inspect cited retained records. If the authenticated app is unavailable, narrate only; do not substitute invented screenshots or imply this saved example is representative.",
        "text": {
            "From company to evidence.": "Follow one saved report.",
            "01": "01",
            "Select the legal entity": "Open the saved company",
            "02": "02",
            "Collect public sources": "Inspect governance and filings",
            "03": "03",
            "AI structures findings": "Open the evidence inspector",
            "04": "04",
            "Review & save report": "Compare history; ask a follow-up",
            "2 Tesco runs · 2 verified traces": "Saved Tesco evidence · no new run",
            "Human review required": "SCREENSHOT SLOT · INSERT AFTER MANUAL ACCEPTANCE",
        },
    },
    {
        "label": "USER-REPORTED BENCHMARK · n=1",
        "notes": "6:15–7:15 | The founder reports a matched Greggs PLC (00502851) task on 2 December 2026: 30 minutes manual research; 24 seconds automated CompanyScope end-to-end research; 3 minutes human review; and 3.4 minutes combined assisted time. The difference is 26.6 minutes, or 88.67% of the manual time. Separately, the user inspected LangSmith trace 329cf833-c718-4b95-8ada-f13379daab7a: run companyscope.round1.corporate_research, succeeded, GB, backend duration 19.194724 seconds, seven findings (five labelled supported and two unverified). The trace's company-name SHA-256 a761972403b21397c969868ce2d6c094ae0ab5865b9c5b1876a5ca86cb094c5d matches lowercase greggs plc, corroborating identity. The trace view hashes the company name and summary. The exact link between that trace and the separately timed 24-second benchmark execution is not independently established; backend and end-to-end timings must remain distinct. The founder also reports their review found no incorrect or missing information. This is one user-reported company/task (n=1), with possible familiarity and order bias. There is no fact-opportunity denominator or independent quality adjudication, so neither the user observation nor five trace dispositions is an accuracy score. No token usage or cost metadata was shown. Separately, deterministic synthetic tests matched 4/9 historical, 8/9 current and 36/36 expanded checks; these are not semantic AI accuracy.",
        "text": {
            "Companies change. Evidence must keep up.": "One matched task. A measurable difference.",
            "5.48m": "26.6 min",
            "Companies on UK register · 31 Mar 2026": "user-reported time saved · Greggs PLC",
            "787,120": "88.67%",
            "Dissolutions in 2025–26 · +8.31% YoY": "user-reported reduction · n=1",
            "Dissolutions +8.31%\nIncorporations +1.67%": "30 min manual\n3.4 min assisted total",
            "Refresh company status before relying on old evidence.": "Founder reported zero issues found; not independently quality-validated.",
            "Companies House · Table A1\nTableau: 10 years · 7 metrics": "19.19 sec backend trace · separate from timed run\nCompany identity corroborated · n=1 benchmark",
        },
    },
    {
        "label": "BUSINESS VALUE · ILLUSTRATIVE ROI",
        "notes": "7:15–8:05 | At the user's request, apply the one reported 26.6-minute saving to an illustrative 100 company checks per month and €50/hour. That produces €26,600 potential annual gross labor value, before any implementation or operating costs. It is not a forecast or guaranteed cash saving. To show the difference between gross value and net ROI, compare that value against the existing base cost assumptions: €37,487.18 at 12 months and €47,461.54 at 36 months. The resulting illustrative net ROI is about −29.0% at 12 months and +68.1% over 36 months, assuming the same benchmark result and volume persist. The €50/hour, 100 monthly checks and cost inputs are assumptions; the one-time result is user-reported and unvalidated. Keep the existing conservative, base and optimistic scenarios as separate assumptions. The calculated OpenAI token estimate remains distinct from an invoice.",
        "text": {
            "Prove it.Then scale.": ("Test value.", "Then decide."),
            "POC CLOSEOUT": "BASE CASE · ASSUMPTIONS",
            "€3,250": "€26,600",
            "5 person-days × €650": "potential annual gross labor value",
            "1–2 weeks": "1,200 checks/year · assumed",
            "Planning estimate, not a quote": "Illustrative · not guaranteed",
            "Measure review time.Check evidence quality.": ("€50/hour · assumed", "26.6 min/check · user-reported"),
            "Approve the POC. Validate the value. Scale with confidence.": "Gross labor value is before modeled costs.",
            "Pilot: €9,750 · 3–4 additional weeksLean rollout: €32,500 · 10–14 weeks total": (
                "Benchmark-based net ROI: −29% at 12m · +68% at 36m",
                "Existing base cost assumptions · measured result not guaranteed",
            ),
        },
    },
    {
        "label": "RISK MANAGEMENT",
        "notes": "8:05–8:50 | Three practical risks are wrong-entity attribution, incomplete or stale public records, and over-reliance on an AI interpretation. Controls include exact registration-number selection, official registry evidence for registry facts, visible source/date/coverage state, preserved contradictions, workspace authorization and qualified human review. The product does not infer that an empty PSC record proves no beneficial owner, that an outstanding charge proves debt distress, or that quote matching proves semantic support. Before any pilot, check tenant isolation and the end-to-end source-review workflow. Residual risk remains and should be owned by the firm sponsor and reviewers.",
        "text": {
            "The work beforethe work.": ("Make risk", "visible and reviewable."),
            "50–250": "3",
            "employee firm": "priority risks",
            "01": "01",
            "Find": "Wrong entity",
            "Fragmented sources": "Exact registration number",
            "02": "02",
            "Assemble": "Incomplete coverage",
            "Manual synthesis": "Show gaps and freshness",
            "03": "03",
            "Check": "Over-reliance",
            "Uncertain evidence": "Human review required",
            "A search result is not a fact.": "Empty register data is not proof of absence; a charge is not proof of debt.",
        },
    },
    {
        "label": "EU AI ACT + DATA PROTECTION",
        "notes": "8:50–9:35 | The compliance documents are preliminary screening, not legal opinions or certification. The stated UK use supports preliminary research and human review, not an automated legal or financial decision. The assessment does not identify an intended high-risk use on the current facts, but final classification depends on the actual intended purpose, role and context; reassess before deployment. For UK GDPR, controller/processor roles, lawful basis, notices, retention, rights handling, provider contracts and international transfers remain to be confirmed. The DPIA screen should be repeated against the actual pilot scale and data flows. EU/German use would add a separate EU AI Act/GDPR and local-law review before market entry.",
        "text": {
            "One engine. Two entry paths.": "Compliance is a gate—not a badge.",
            "Authenticated access · explicit entity selection · server-side credentials": "Preliminary UK assessment · confirm roles, use and actual pilot data before launch",
            "Browser app": "UK GDPR",
            "React · Supabase Auth": "Roles · basis · notices",
            "n8n POC": "EU AI Act",
            "Single-use research grant": "Screen the intended purpose",
            "FastAPI": "Human review",
            "Companies House + Tavily": "No automated legal decision",
            "GPT-4o-mini analysis": "Risk classification is contextual",
            "Evidence checks": "Document and reassess",
            "Supabase": "Data governance",
            "Reports + dated snapshots": "Retention + deletion",
            "Sources + findings": "Rights + source handling",
            "Workspace isolation": "Provider transfers to verify",
            "LangSmith": "Germany later",
            "Traces · latency · failure categories": "Separate EU and local review",
            "Human reviewbefore legal reliance.": ("DPIA screen", "before supervised pilot."),
        },
    },
    {
        "label": "RECOMMENDATION",
        "notes": "9:35–10:00 | The one reported Greggs comparison is a useful business-value signal, not a basis for a universal claim. Recommend independent review and a larger matched sample before generalizing either time savings or quality. Then, only if a company sponsor, reviewer capacity, privacy/security review and evidence quality are acceptable, propose a small supervised UK pilot with agreed measurements and stop/revise/go gates. Keep Germany as later discovery after UK evidence and separate jurisdictional review. Do not claim a pilot is approved or underway. Final application screenshots and visual finish remain reserved. Close with the decision question, then leave remaining time for Q&A.",
        "text": {
            "Prove it.Then scale.": ("Prove the value.", "Then decide."),
            "POC CLOSEOUT": "NEXT DECISION",
            "€3,250": "UK PILOT",
            "5 person-days × €650": "Only after benchmark + review",
            "1–2 weeks": "Germany later",
            "Planning estimate, not a quote": "A proposed gate, not approval",
            "Measure review time.Check evidence quality.": (
                "Repeat with independent reviewers.",
                "Agree quality measures before pilot.",
            ),
            "Approve the POC. Validate the value. Scale with confidence.": "Use the n=1 result as a signal; validate before scale.",
            "Pilot: €9,750 · 3–4 additional weeksLean rollout: €32,500 · 10–14 weeks total": (
                "Broaden the benchmark; validate quality",
                "Final app screenshots + visual finish reserved",
            ),
        },
    },
]


def qn(prefix: str, name: str) -> str:
    return f"{{{NS[prefix]}}}{name}"


def _text_runs(shape: ET.Element) -> list[ET.Element]:
    return shape.findall(".//a:t", NS)


def _replace_slide_text(xml: bytes, replacements: dict[str, str | tuple[str, ...]], slide_number: int) -> bytes:
    root = ET.fromstring(xml)
    seen: set[str] = set()
    for shape in root.findall(".//p:sp", NS):
        runs = _text_runs(shape)
        if not runs:
            continue
        old = "".join(run.text or "" for run in runs)
        new: str | tuple[str, ...] | None = replacements.get(old)
        if old == "COMPANYSCOPE":
            new = old
        if old == "IRONHACK  /  ROUND 1":
            new = "IRONHACK  /  ROUND 2"
        if re.fullmatch(r"\d{2} / 07", old):
            new = f"{slide_number:02d} / 10"
        if new is None:
            raise ValueError(f"Unmapped visible text on slide {slide_number}: {old!r}")
        seen.add(old)
        values = (new,) if isinstance(new, str) else new
        if len(values) > len(runs):
            raise ValueError(f"Replacement has more styled runs than its template: {old!r}")
        for index, run in enumerate(runs):
            run.text = values[index] if index < len(values) else ""
            if run.text and (run.text[:1].isspace() or run.text[-1:].isspace()):
                run.set(qn("xml", "space"), "preserve")
    missing = set(replacements) - seen
    if missing:
        raise ValueError(f"Replacement keys not present on slide {slide_number}: {sorted(missing)}")
    return ET.tostring(root, encoding="UTF-8", xml_declaration=True)


def _update_notes(xml: bytes, notes: str) -> bytes:
    root = ET.fromstring(xml)
    body = None
    for shape in root.findall(".//p:sp", NS):
        placeholder = shape.find("./p:nvSpPr/p:nvPr/p:ph", NS)
        if placeholder is not None and placeholder.get("type") == "body":
            body = shape
            break
    if body is None:
        raise ValueError("PowerPoint notes body placeholder not found")
    tx_body = body.find("./p:txBody", NS)
    assert tx_body is not None
    paragraphs = tx_body.findall("./a:p", NS)
    paragraph = paragraphs[0] if paragraphs else ET.SubElement(tx_body, qn("a", "p"))
    for extra in paragraphs[1:]:
        tx_body.remove(extra)
    for child in list(paragraph):
        paragraph.remove(child)
    run = ET.SubElement(paragraph, qn("a", "r"))
    ET.SubElement(run, qn("a", "rPr"), {"lang": "en-US"})
    ET.SubElement(run, qn("a", "t")).text = notes
    return ET.tostring(root, encoding="UTF-8", xml_declaration=True)


def _source_note_part(source_slide: int, source_rels: dict[str, bytes]) -> tuple[str, str]:
    rel_path = f"ppt/slides/_rels/slide{source_slide}.xml.rels"
    rel_root = ET.fromstring(source_rels[rel_path])
    note_rel = next(
        item
        for item in rel_root.findall("rel:Relationship", NS)
        if item.get("Type", "").endswith("/notesSlide")
    )
    target = note_rel.get("Target", "")
    note_file = "ppt/" + target.replace("../", "")
    match = re.search(r"notesSlide(\d+)\.xml$", note_file)
    if not match:
        raise ValueError(f"Unexpected notes slide target {target!r}")
    return note_file, rel_path


def _slide_text_map(index: int) -> dict[str, str | tuple[str, ...]]:
    mapping = dict(SLIDES[index - 1]["text"])
    source_headers = {
        1: "EXECUTIVE PITCH",
        2: "THE PROBLEM",
        3: "SECTOR EVIDENCE",
        4: "RECOMMENDATION",
        5: "ARCHITECTURE",
        6: "HOW IT WORKS",
        7: "THE DECISION",
    }
    mapping[source_headers[SLIDE_SOURCES[index - 1]]] = str(SLIDES[index - 1]["label"])
    return mapping


def build() -> None:
    with ZipFile(SOURCE) as source:
        original = {name: source.read(name) for name in source.namelist()}

    slide_sources = {i: source for i, source in enumerate(SLIDE_SOURCES, start=1)}
    note_sources: dict[int, str] = {}
    for index, source_slide in slide_sources.items():
        note_sources[index], _ = _source_note_part(source_slide, original)

    output = dict(original)
    # Replace the seven original slide parts in the new copy; the source deck is untouched.
    for index in range(1, 8):
        source_slide = slide_sources[index]
        output[f"ppt/slides/slide{index}.xml"] = _replace_slide_text(
            original[f"ppt/slides/slide{source_slide}.xml"],
            _slide_text_map(index),
            index,
        )
        output[f"ppt/notesSlides/notesSlide{index}.xml"] = _update_notes(
            original[note_sources[index]], str(SLIDES[index - 1]["notes"])
        )

    presentation = ET.fromstring(original["ppt/presentation.xml"])
    rels = ET.fromstring(original["ppt/_rels/presentation.xml.rels"])
    rels_by_id = {item.get("Id"): item for item in rels.findall("rel:Relationship", NS)}
    existing_rids = [int(match.group(1)) for rid in rels_by_id if (match := re.fullmatch(r"rId(\d+)", rid or ""))]
    next_rid = max(existing_rids, default=0) + 1
    slide_list = presentation.find("./p:sldIdLst", NS)
    if slide_list is None:
        raise ValueError("Slide ID list not found in source presentation")

    content_types = ET.fromstring(original["[Content_Types].xml"])
    slide_content_type = "application/vnd.openxmlformats-officedocument.presentationml.slide+xml"
    notes_content_type = "application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"
    for index in range(8, 11):
        source_slide = slide_sources[index]
        source_slide_path = f"ppt/slides/slide{source_slide}.xml"
        source_rel_path = f"ppt/slides/_rels/slide{source_slide}.xml.rels"
        output[f"ppt/slides/slide{index}.xml"] = _replace_slide_text(
            original[source_slide_path], _slide_text_map(index), index
        )
        slide_rels = ET.fromstring(original[source_rel_path])
        notes_relation = next(
            relation
            for relation in slide_rels.findall("rel:Relationship", NS)
            if relation.get("Type", "").endswith("/notesSlide")
        )
        notes_relation.set("Target", f"../notesSlides/notesSlide{index}.xml")
        output[f"ppt/slides/_rels/slide{index}.xml.rels"] = ET.tostring(
            slide_rels, encoding="UTF-8", xml_declaration=True
        )
        note_file = note_sources[index]
        output[f"ppt/notesSlides/notesSlide{index}.xml"] = _update_notes(
            original[note_file], str(SLIDES[index - 1]["notes"])
        )
        note_rels_path = str(Path(note_file).parent / "_rels" / (Path(note_file).name + ".rels"))
        note_rels = ET.fromstring(original[note_rels_path])
        slide_relation = next(
            relation
            for relation in note_rels.findall("rel:Relationship", NS)
            if relation.get("Type", "").endswith("/slide")
        )
        slide_relation.set("Target", f"../slides/slide{index}.xml")
        output[f"ppt/notesSlides/_rels/notesSlide{index}.xml.rels"] = ET.tostring(
            note_rels, encoding="UTF-8", xml_declaration=True
        )

        rel_id = f"rId{next_rid}"
        next_rid += 1
        ET.SubElement(
            rels,
            qn("rel", "Relationship"),
            {
                "Id": rel_id,
                "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide",
                "Target": f"slides/slide{index}.xml",
            },
        )
        ET.SubElement(
            slide_list,
            qn("p", "sldId"),
            {"id": str(260 + index), qn("r", "id"): rel_id},
        )
        ET.SubElement(content_types, qn("ct", "Override"), {"PartName": f"/ppt/slides/slide{index}.xml", "ContentType": slide_content_type})
        ET.SubElement(content_types, qn("ct", "Override"), {"PartName": f"/ppt/notesSlides/notesSlide{index}.xml", "ContentType": notes_content_type})

    output["ppt/presentation.xml"] = ET.tostring(presentation, encoding="UTF-8", xml_declaration=True)
    output["ppt/_rels/presentation.xml.rels"] = ET.tostring(rels, encoding="UTF-8", xml_declaration=True)
    output["[Content_Types].xml"] = ET.tostring(content_types, encoding="UTF-8", xml_declaration=True)

    app = ET.fromstring(original["docProps/app.xml"])
    slides_count = app.find("./{*}Slides")
    if slides_count is not None:
        slides_count.text = "10"
    titles = app.find("./{*}TitlesOfParts/{*}vector")
    if titles is not None:
        values = titles.findall("./{*}variant")
        for value in values:
            if value.find("./{*}lpstr") is not None:
                titles.remove(value)
        for title in ["CompanyScope Round 2"] + [str(item["label"]) for item in SLIDES]:
            variant = ET.SubElement(titles, qn("vt", "variant"))
            ET.SubElement(variant, qn("vt", "lpstr")).text = title
        titles.set("size", str(len(titles)))
    output["docProps/app.xml"] = ET.tostring(app, encoding="UTF-8", xml_declaration=True)

    core = ET.fromstring(original["docProps/core.xml"])
    title = core.find("./{http://purl.org/dc/elements/1.1/}title")
    if title is not None:
        title.text = "CompanyScope — Round 2 Executive Presentation"
    output["docProps/core.xml"] = ET.tostring(core, encoding="UTF-8", xml_declaration=True)

    with ZipFile(OUTPUT, "w", compression=ZIP_DEFLATED) as package:
        for name, payload in output.items():
            package.writestr(name, payload)
    validate(OUTPUT)
    print(f"Built editable 10-slide presentation: {OUTPUT}")


def validate(path: Path) -> None:
    with ZipFile(path) as package:
        if package.testzip() is not None:
            raise ValueError("PowerPoint ZIP integrity check failed")
        names = set(package.namelist())
        slide_parts = sorted(
            (name for name in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)),
            key=lambda name: int(re.search(r"slide(\d+)", name).group(1)),
        )
        note_parts = sorted(
            (name for name in names if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml", name)),
            key=lambda name: int(re.search(r"notesSlide(\d+)", name).group(1)),
        )
        if len(slide_parts) != 10 or len(note_parts) != 10:
            raise ValueError(f"Expected 10 slides and 10 notes parts; got {len(slide_parts)} and {len(note_parts)}")
        all_slide_text: list[str] = []
        for part in slide_parts:
            root = ET.fromstring(package.read(part))
            all_slide_text.extend(item.text or "" for item in root.findall(".//a:t", NS))
        all_notes = " ".join(
            (item.text or "")
            for part in note_parts
            for item in ET.fromstring(package.read(part)).findall(".//a:t", NS)
        )
        visible = " ".join(all_slide_text)
        for required in (
            "26.6 min",
            "88.67%",
            "€26,600",
            "SCREENSHOT SLOT",
            "Final app screenshots + visual finish reserved",
        ):
            if required not in visible:
                raise ValueError(f"Required content placeholder or result missing: {required}")
        for required in (
            "Live MVP demo",
            "Germany",
            "Q&A",
            "4/9",
            "8/9",
            "36/36",
            "familiarity",
            "329cf833-c718-4b95-8ada-f13379daab7a",
            "19.194724 seconds",
            "exact link",
            "No token usage or cost metadata",
        ):
            if required.casefold() not in all_notes.casefold():
                raise ValueError(f"Presenter notes are missing {required!r}")
        presentation = ET.fromstring(package.read("ppt/presentation.xml"))
        if len(presentation.findall(".//p:sldId", NS)) != 10:
            raise ValueError("Presentation slide list does not contain ten entries")


if __name__ == "__main__":
    build()
