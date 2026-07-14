"""
Autonomous Business Intelligence Agent — Report Agent
=====================================================

AI-supported Report Agent. Generates a structured, professional PDF report
from executive intelligence insights and analytics metrics.
"""

from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    Image,
)
from reportlab.pdfgen import canvas

from backend.agents.base_agent import AgentInput, AgentOutput, BaseAgent
from backend.config.settings import settings

logger = logging.getLogger(__name__)


class NumberedCanvas(canvas.Canvas):
    """Canvas class to dynamically compute page count and draw custom header/footer (Page X of Y)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        # Suppress header and footer on cover page (page 1)
        if self._pageNumber == 1:
            return

        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#555555"))

        # Running Header
        self.drawString(54, 785, "Autonomous BI Agent — Business Performance Report")
        self.setStrokeColor(colors.HexColor("#dddddd"))
        self.setLineWidth(0.5)
        self.line(54, 778, 558, 778)

        # Running Footer
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 42, page_str)
        self.drawString(54, 42, "Confidential · Autonomous Business Advisor Insight")
        self.line(54, 52, 558, 52)

        self.restoreState()


class ReportAgent(BaseAgent):
    """Agent responsible for compiling strategic CBO and analytics summaries into PDFs."""

    @property
    def name(self) -> str:
        return "ReportAgent"

    async def validate_input(self, agent_input: AgentInput) -> bool:
        """Verify that input contains the mandatory filename and executive_report keys."""
        if agent_input is None or not isinstance(agent_input.data, dict):
            logger.warning("Validation failed: input is not a dictionary")
            return False

        data = agent_input.data
        if "filename" not in data or "executive_report" not in data:
            logger.warning("Validation failed: missing 'filename' or 'executive_report' keys")
            return False
        return True

    async def execute(self, agent_input: AgentInput) -> AgentOutput:
        """Execute PDF generation using ReportLab flowables.

        Args:
            agent_input: Standardised envelope containing data dict with:
                         - filename
                         - executive_report
                         - analytics_report (optional)

        Returns:
            AgentOutput containing a dictionary with report metadata.
        """
        if not await self.validate_input(agent_input):
            return AgentOutput(
                data=None,
                metadata={},
                status="failed",
                errors=["Input validation failed. Expected dict with filename and executive_report."],
            )

        data = agent_input.data
        filename = data["filename"]
        executive_report = data["executive_report"]
        analytics_report = data.get("analytics_report")

        # Create output path
        safe_stem = Path(filename).stem.replace(" ", "_")
        report_filename = f"{safe_stem}_executive_report.pdf"
        output_path = settings.REPORT_DIR / report_filename

        try:
            # Generate PDF in a thread executor to prevent blocking asyncio
            loop = asyncio.get_running_loop()
            size_bytes = await loop.run_in_executor(
                None,
                self._generate_pdf_sync,
                filename,
                executive_report,
                analytics_report,
                output_path,
            )
        except Exception as exc:
            logger.exception("ReportAgent PDF generation failed: %s", exc)
            return AgentOutput(
                data=None,
                metadata={},
                status="failed",
                errors=[f"PDF generation failed: {exc}"],
            )

        # Upload to Supabase Storage (best-effort, non-fatal)
        storage_url = self._upload_to_supabase_storage(output_path, report_filename)

        result = {
            "report_filename": report_filename,
            "report_path": str(output_path),
            "size_bytes": size_bytes,
            "storage_url": storage_url,
        }

        return AgentOutput(
            data=result,
            metadata={"report_metadata": result},
            status="success",
            errors=[],
        )

    @staticmethod
    def _upload_to_supabase_storage(
        output_path: Path,
        report_filename: str,
    ) -> str | None:
        """Upload a generated PDF to Supabase Storage and return a signed URL.

        Uses the ``reports`` bucket with a 3600-second (1-hour) signed URL expiry.
        Failure is non-fatal — the local PDF file is still available.

        Returns:
            Signed URL string on success, or None on failure.
        """
        try:
            from backend.database.connection import get_supabase_client

            client = get_supabase_client()
            if client is None:
                logger.debug("Supabase client not available — skipping report upload.")
                return None

            pdf_bytes = output_path.read_bytes()

            client.storage.from_("reports").upload(
                path=report_filename,
                file=pdf_bytes,
                file_options={"content-type": "application/pdf", "upsert": "true"},
            )

            # Generate a signed URL with explicit 3600-second (1-hour) expiry
            signed = client.storage.from_("reports").create_signed_url(
                report_filename, 3600
            )
            signed_url = signed.get("signedURL") or signed.get("signedUrl")

            logger.info(
                "PDF uploaded to Supabase Storage: reports/%s (signed URL expiry: 3600s)",
                report_filename,
            )
            return signed_url

        except Exception:
            logger.warning(
                "Failed to upload PDF to Supabase Storage (non-fatal). "
                "Local PDF is still available at %s",
                output_path,
                exc_info=True,
            )
            return None

    def _generate_pdf_sync(
        self,
        filename: str,
        executive_report: dict[str, Any],
        analytics_report: dict[str, Any] | None,
        output_path: Path,
    ) -> int:
        """Generate a consulting-grade retail PDF report."""
        styles = getSampleStyleSheet()
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            rightMargin=2 * cm,
            leftMargin=2 * cm,
            topMargin=2.2 * cm,
            bottomMargin=2.2 * cm,
        )

        # ── Theme Colors ───────────────────────────────────────────────────────
        brand_dark = colors.HexColor("#0f0c29")
        brand_mid = colors.HexColor("#302b63")
        brand_accent = colors.HexColor("#667eea")
        green_color = colors.HexColor("#27ae60")
        yellow_color = colors.HexColor("#f39c12")
        red_color = colors.HexColor("#e74c3c")
        border_grey = colors.HexColor("#e2e8f0")

        # ── Typography & Styles ────────────────────────────────────────────────
        title_style = ParagraphStyle(
            "CoverTitle",
            parent=styles["Title"],
            fontSize=28,
            leading=34,
            textColor=brand_dark,
            fontName="Helvetica-Bold",
            spaceAfter=8,
            alignment=0, # Left
        )
        subtitle_style = ParagraphStyle(
            "CoverSubtitle",
            parent=styles["Normal"],
            fontSize=12,
            leading=18,
            textColor=colors.HexColor("#4a5568"),
            spaceAfter=15,
        )
        section_heading_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading1"],
            fontSize=15,
            leading=20,
            spaceBefore=15,
            spaceAfter=6,
            textColor=brand_mid,
            fontName="Helvetica-Bold",
            keepWithNext=True,
        )
        sub_heading_style = ParagraphStyle(
            "SubHeading",
            parent=styles["Heading2"],
            fontSize=11,
            leading=15,
            spaceBefore=10,
            spaceAfter=4,
            textColor=brand_accent,
            fontName="Helvetica-Bold",
            keepWithNext=True,
        )
        body_style = ParagraphStyle(
            "Body",
            parent=styles["Normal"],
            fontSize=9.5,
            leading=14.5,
            spaceAfter=6,
        )
        bullet_style = ParagraphStyle(
            "Bullet",
            parent=styles["Normal"],
            fontSize=9.5,
            leading=14,
            spaceAfter=4,
            leftIndent=15,
        )
        metadata_label_style = ParagraphStyle(
            "MetaLabel",
            parent=styles["Normal"],
            fontSize=9,
            fontName="Helvetica-Bold",
            textColor=brand_mid,
        )
        metadata_val_style = ParagraphStyle(
            "MetaVal",
            parent=styles["Normal"],
            fontSize=9,
            textColor=colors.HexColor("#4a5568"),
        )
        disclaimer_style = ParagraphStyle(
            "Disclaimer",
            parent=styles["Normal"],
            fontSize=7.5,
            leading=11,
            textColor=colors.HexColor("#718096"),
            spaceBefore=20,
        )

        def _hr(color=border_grey, thickness=0.5, space=6) -> HRFlowable:
            return HRFlowable(width="100%", thickness=thickness, color=color, spaceAfter=space)

        story: list[Any] = []
        safe_stem = output_path.stem

        # ── Matplotlib Chart Generation ────────────────────────────────────────
        img_path = None
        if analytics_report:
            top_prods = analytics_report.get("top_lists", {}).get("top_products", [])
            if top_prods:
                try:
                    import matplotlib
                    matplotlib.use('Agg')
                    import matplotlib.pyplot as plt

                    names = [p.get("product", "")[:12] for p in top_prods[:5]]
                    revs = [p.get("revenue", 0.0) for p in top_prods[:5]]

                    fig, ax = plt.subplots(figsize=(6, 2.5))
                    colors_list = ['#1a1a2e', '#16213e', '#0f3460', '#533483', '#3f72af']
                    bars = ax.bar(names, revs, color=colors_list[:len(names)], edgecolor='#dddddd', width=0.45)

                    ax.set_title("Top 5 Products by Revenue (INR)", fontsize=9, fontweight='bold', color='#1a1a2e')
                    ax.spines['top'].set_visible(False)
                    ax.spines['right'].set_visible(False)
                    ax.spines['left'].set_color('#cccccc')
                    ax.spines['bottom'].set_color('#cccccc')
                    ax.tick_params(axis='both', colors='#555555', labelsize=8)

                    # Add value labels
                    for bar in bars:
                        height = bar.get_height()
                        ax.text(bar.get_x() + bar.get_width()/2.0, height, f"INR {height:,.0f}", ha='center', va='bottom', fontsize=7, color='#333333')

                    plt.tight_layout()
                    img_path = str(output_path.parent / f"tmp_chart_{safe_stem}.png")
                    plt.savefig(img_path, dpi=200, transparent=True)
                    plt.close()
                except Exception as e:
                    logger.warning("Failed to generate matplotlib chart for PDF: %s", e)

        # ───────────────────────────────────────────────────────────────────────
        # PAGE 1: COVER PAGE
        # ───────────────────────────────────────────────────────────────────────
        story.append(Spacer(1, 1.5 * cm))
        story.append(Paragraph("BUSINESS INTELLIGENCE REPORT", title_style))
        story.append(Paragraph("AI-assisted strategic diagnostic of operational and sales transactional data", subtitle_style))
        story.append(Spacer(1, 0.5 * cm))
        story.append(_hr(brand_accent, thickness=3.0, space=15))
        story.append(Spacer(1, 1.5 * cm))

        # Metadata Table
        meta_data = [
            [Paragraph("Target File", metadata_label_style), Paragraph(filename, metadata_val_style)],
            [Paragraph("Generated At", metadata_label_style), Paragraph(datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), metadata_val_style)],
            [Paragraph("Report Version", metadata_label_style), Paragraph("v1.0.0 (Production)", metadata_val_style)],
            [Paragraph("Classification", metadata_label_style), Paragraph("Confidential / Small Business Advisory", metadata_val_style)],
        ]
        meta_table = Table(meta_data, colWidths=[5 * cm, 11 * cm])
        meta_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#f7fafc")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 2 * cm))

        # TOC Card
        story.append(Paragraph("<b>Table of Contents</b>", sub_heading_style))
        story.append(_hr())
        toc_lines = [
            ("1. Executive Summary", "Page 2"),
            ("2. Business Health & Data Quality Checklist", "Page 2"),
            ("3. Sales & Product Distribution Graph", "Page 3"),
            ("4. Strategic Action Plan & Business Roadmap", "Page 4"),
            ("5. Detailed Diagnostic Analysis", "Page 5"),
            ("6. Data Appendix", "Page 5"),
        ]
        toc_style = ParagraphStyle("TOCLine", parent=styles["Normal"], fontSize=9.5, leading=16)
        for sec, pg in toc_lines:
            toc_text = f"<b>{sec}</b>" + " . " * 38 + f" {pg}"
            story.append(Paragraph(toc_text, toc_style))

        story.append(PageBreak())

        # ───────────────────────────────────────────────────────────────────────
        # PAGE 2: EXECUTIVE SUMMARY & HEALTH
        # ───────────────────────────────────────────────────────────────────────
        summary = executive_report.get("executive_summary", "")
        if summary:
            story.append(Paragraph("1. Executive Summary", section_heading_style))
            story.append(_hr())
            story.append(Paragraph(summary, body_style))
            story.append(Spacer(1, 0.4 * cm))

        score = executive_report.get("business_health_score", 0)
        confidence = executive_report.get("confidence_score", 0)

        story.append(Paragraph("2. Business Health & Data Quality Checklist", section_heading_style))
        story.append(_hr())

        if score >= 75:
            lbl = "Healthy"
            score_color = green_color
        elif score >= 50:
            lbl = "Needs Attention"
            score_color = yellow_color
        else:
            lbl = "Critical Issues"
            score_color = red_color

        health_data = [
            ["Business Health Index", f"{score} / 100 — {lbl}"],
            ["Advisor Diagnostic Confidence", f"{confidence}%"],
        ]
        health_table = Table(health_data, colWidths=[7 * cm, 9.5 * cm])
        health_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), brand_mid),
            ("TEXTCOLOR", (0, 0), (0, -1), colors.white),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9.5),
            ("TEXTCOLOR", (1, 0), (1, 0), score_color),
            ("GRID", (0, 0), (-1, -1), 0.5, border_grey),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(health_table)
        story.append(Spacer(1, 0.25 * cm))

        score_breakdown = executive_report.get("score_breakdown", [])
        if score_breakdown:
            story.append(Paragraph("<b>Score Contribution Factors</b>", sub_heading_style))
            bd_rows = [["Factor Explanations", "Impact"]]
            for item in score_breakdown:
                f_text = item.get("factor", "") if isinstance(item, dict) else str(item)
                pts = item.get("points", 0) if isinstance(item, dict) else 0
                pts_str = f"+{pts}" if pts > 0 else str(pts)
                bd_rows.append([f_text, pts_str])
            bd_rows.append(["Final Health Score", str(score)])

            bd_table = Table(bd_rows, colWidths=[13.5 * cm, 3 * cm])
            bd_cmds = [
                ("BACKGROUND", (0, 0), (-1, 0), brand_dark),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, border_grey),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#f8fafc")),
            ]
            for r_idx in range(1, len(bd_rows) - 1):
                pts_val = bd_rows[r_idx][1]
                pt_color = green_color if pts_val.startswith("+") else (red_color if pts_val.startswith("-") else colors.black)
                bd_cmds.append(("TEXTCOLOR", (1, r_idx), (1, r_idx), pt_color))
                bd_cmds.append(("FONTNAME", (1, r_idx), (1, r_idx), "Helvetica-Bold"))

            bd_table.setStyle(TableStyle(bd_cmds))
            story.append(bd_table)

        story.append(PageBreak())

        # ───────────────────────────────────────────────────────────────────────
        # PAGE 3: SALES DISTRIBUTION & PRODUCT CHART
        # ───────────────────────────────────────────────────────────────────────
        story.append(Paragraph("3. Sales & Product Distribution Graph", section_heading_style))
        story.append(_hr())

        if img_path and os.path.exists(img_path):
            story.append(Image(img_path, width=15 * cm, height=6.25 * cm))
            story.append(Spacer(1, 0.4 * cm))

        # Growth Opportunities
        opps = executive_report.get("top_opportunities", [])
        if opps:
            story.append(Paragraph("🌟 Strategic Opportunities", sub_heading_style))
            for i, op in enumerate(opps[:3], 1):
                story.append(Paragraph(f"• <b>Opportunity #{i}:</b> {op}", bullet_style))

        # Risks
        risks = executive_report.get("top_risks", [])
        if risks:
            story.append(Spacer(1, 0.3 * cm))
            story.append(Paragraph("⚠️ Key Risks to Monitor", sub_heading_style))
            for i, rk in enumerate(risks[:3], 1):
                story.append(Paragraph(f"• <b>Risk #{i}:</b> {rk}", bullet_style))

        story.append(PageBreak())

        # ───────────────────────────────────────────────────────────────────────
        # PAGE 4: BUSINESS IMPROVEMENT ROADMAP
        # ───────────────────────────────────────────────────────────────────────
        story.append(Paragraph("4. Strategic Action Plan & Business Roadmap", section_heading_style))
        story.append(_hr())

        # Tomorrow checklist
        tomorrow_actions = executive_report.get("tomorrow_actions", [])
        priority_actions = executive_report.get("priority_actions", [])
        action_list = tomorrow_actions if tomorrow_actions else priority_actions

        if action_list:
            story.append(Paragraph("<b>Priority Action Checklist</b>", sub_heading_style))
            for i, act in enumerate(action_list[:5], 1):
                story.append(Paragraph(f"<b>[  ] #{i}:</b> {act}", bullet_style))
            story.append(Spacer(1, 0.4 * cm))

        # Roadmap Timeline
        story.append(Paragraph("<b>Business Improvement Roadmap</b>", sub_heading_style))

        roadmap_data = [
            [
                Paragraph("<b>⚡ TODAY</b>", metadata_label_style),
                Paragraph("<b>🗓️ THIS WEEK</b>", metadata_label_style),
                Paragraph("<b>🌟 THIS MONTH</b>", metadata_label_style)
            ],
            [
                Paragraph("<br/>".join(f"• {x}" for x in action_list[:2]), body_style),
                Paragraph("<br/>".join(f"• {x}" for x in priority_actions[1:3]), body_style),
                Paragraph("<br/>".join(f"• {x}" for x in opps[:2]), body_style)
            ]
        ]
        roadmap_table = Table(roadmap_data, colWidths=[5.5 * cm, 5.5 * cm, 5.5 * cm])
        roadmap_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f8fafc")),
            ("GRID", (0, 0), (-1, -1), 0.5, border_grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(roadmap_table)

        impact = executive_report.get("estimated_business_impact", "")
        if impact and impact != "N/A":
            story.append(Spacer(1, 0.4 * cm))
            story.append(Paragraph("<b>Expected Financial Impact</b>", sub_heading_style))
            story.append(Paragraph(impact, body_style))

        story.append(PageBreak())

        # ───────────────────────────────────────────────────────────────────────
        # PAGE 5: DETAILED DIAGNOSTIC & APPENDIX
        # ───────────────────────────────────────────────────────────────────────
        story.append(Paragraph("5. Detailed Diagnostic Analysis", section_heading_style))
        story.append(_hr())

        analysis_sections = [
            ("Revenue Patterns", "revenue_analysis"),
            ("Profit & Costs Diagnostic", "profit_analysis"),
            ("Inventory Stock Diagnostic", "inventory_analysis"),
            ("Customers & Demographics", "customer_analysis"),
        ]
        for section_title, key in analysis_sections:
            content = executive_report.get(key, "")
            if content and content != "N/A":
                story.append(Paragraph(section_title, sub_heading_style))
                story.append(Paragraph(str(content), body_style))
                story.append(Spacer(1, 0.15 * cm))

        # Appendix
        if analytics_report:
            kpis = analytics_report.get("kpis", {})
            if kpis:
                story.append(Spacer(1, 0.2 * cm))
                story.append(Paragraph("6. Data Appendix — Key Figures", section_heading_style))
                story.append(_hr())

                has_cost = kpis.get("total_cost", 0) > 0

                kpi_display = [
                    ("Total Sales Revenue", f"₹{kpis.get('total_revenue', 0):,.2f}"),
                    ("Total Transactions", f"{kpis.get('total_transactions', 0):,}"),
                    ("Average Sale Value", f"₹{kpis.get('average_transaction_value', 0):,.2f}"),
                    ("Average Selling Price", f"₹{kpis.get('average_selling_price', 0):,.2f}"),
                    ("Total Cost (What you paid for goods)", f"₹{kpis.get('total_cost', 0):,.2f}" if has_cost else "Not Recorded"),
                    ("Gross Profit", f"₹{kpis.get('gross_profit', 0):,.2f}" if has_cost else "Cannot Calculate (Cost Missing)"),
                    ("Profit Margin", f"{kpis.get('profit_margin_pct', 0):.1f}%" if has_cost else "Unknown (Cost Missing)"),
                    ("Unique Customer Count", f"{kpis.get('customer_count', 0):,}"),
                ]

                kpi_rows = [["Business Metric", "Diagnostic Value"]] + [[k, v] for k, v in kpi_display]
                kpi_table = Table(kpi_rows, colWidths=[9 * cm, 7.5 * cm])
                kpi_table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), brand_dark),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f9f9f9"), colors.white]),
                    ("GRID", (0, 0), (-1, -1), 0.5, border_grey),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]))
                story.append(kpi_table)

        # Disclaimer
        story.append(Paragraph(
            "<b>Report Disclaimer:</b> These recommendations are based only on the uploaded data. "
            "Missing, inaccurate, or incomplete information may affect the accuracy and completeness of the conclusions.",
            disclaimer_style
        ))

        # Build PDF
        doc.build(story, canvasmaker=NumberedCanvas)

        # Clean up temporary chart file if it exists
        if img_path and os.path.exists(img_path):
            try:
                os.remove(img_path)
            except Exception:
                pass

        return output_path.stat().st_size
