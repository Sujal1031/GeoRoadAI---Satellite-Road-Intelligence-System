"""
Automated Research & Audit HTML Report Generator for GeoRoadAI.
Generates an executive, responsive, standalone HTML summary with interactive
metrics cards, tables, photogrammetric audit badges, and limitation disclosures.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
import json

from georoadai.core.metadata import RasterMetadata
from georoadai.core.compatibility import CompatibilityReport
from georoadai.registration.engine import RegistrationReport
from georoadai.quality.detector import QualityReport
from georoadai.change.detector import ChangeSummary


def generate_html_report(
    before_meta: RasterMetadata,
    after_meta: RasterMetadata,
    compat_report: CompatibilityReport,
    reg_report: RegistrationReport,
    quality_before: QualityReport,
    quality_after: QualityReport,
    change_summary: ChangeSummary,
    output_html_path: Union[str, Path],
    target_width_m: float = 6.096
) -> Path:
    """
    Generate an executive, research-grade standalone HTML report matching the intro page design.
    """
    out_p = Path(output_html_path)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")

    # Status color classes
    is_reg_ok = reg_report.status.value == "REGISTRATION_SUCCESS"
    reg_color = "#4ade80" if is_reg_ok else "#fbbf24"
    reg_badge_bg = "rgba(74, 222, 128, 0.1)" if is_reg_ok else "rgba(251, 191, 36, 0.1)"
    reg_badge_border = "rgba(74, 222, 128, 0.3)" if is_reg_ok else "rgba(251, 191, 36, 0.3)"

    q_b_color = "#4ade80" if quality_before.overall_quality == "GOOD" else "#fbbf24"
    q_a_color = "#4ade80" if quality_after.overall_quality == "GOOD" else "#fbbf24"

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GeoRoadAI — Temporal Road Change & Width Verification Report</title>
    
    <!-- Editorial Typography: Newsreader (Editorial Serif), Outfit (Modern Sans), JetBrains Mono (Telemetry) -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,300;0,6..72,400;1,6..72,300;1,6..72,400&family=Outfit:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
    
    <style>
        :root {{
            --bg-color: #000000;
            --bg-surface: rgba(13, 15, 20, 0.72);
            --bg-card: rgba(18, 21, 28, 0.65);
            --bg-card-hover: rgba(24, 28, 38, 0.85);
            --bg-subtle: rgba(255, 255, 255, 0.03);
            
            --border-subtle: rgba(255, 255, 255, 0.08);
            --border-card: rgba(255, 255, 255, 0.12);
            --border-focus: rgba(255, 255, 255, 0.3);
            
            --text-primary: #ffffff;
            --text-secondary: rgba(255, 255, 255, 0.70);
            --text-muted: rgba(255, 255, 255, 0.45);
            
            --accent-cyan: #38bdf8;
            --accent-green: #4ade80;
            --accent-red: #f87171;
            --accent-amber: #fbbf24;
            --accent-blue: #60a5fa;
            
            --font-serif: 'Newsreader', Georgia, serif;
            --font-sans: 'Outfit', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            --font-mono: 'JetBrains Mono', monospace;
            
            --radius-sm: 8px;
            --radius-md: 14px;
            --radius-lg: 20px;
            --radius-pill: 9999px;
            
            --shadow-glass: 0 12px 36px -8px rgba(0, 0, 0, 0.65);
            --transition-smooth: 0.24s cubic-bezier(0.16, 1, 0.3, 1);
        }}

        *, *::before, *::after {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}

        html, body {{
            width: 100%;
            min-height: 100%;
            background-color: var(--bg-color);
            color: var(--text-primary);
            font-family: var(--font-sans);
            line-height: 1.6;
            -webkit-font-smoothing: antialiased;
            -moz-osx-font-smoothing: grayscale;
            overflow-x: hidden;
            position: relative;
        }}

        /* ── Gesso Dot-Grid Canvas Background ── */
        #dot-canvas {{
            position: fixed;
            inset: 0;
            z-index: 0;
            display: block;
            pointer-events: none;
            width: 100vw;
            height: 100vh;
        }}

        /* ── Fixed Top Navigation (Matching Intro Page) ── */
        nav.top-nav {{
            position: sticky;
            top: 0;
            left: 0;
            right: 0;
            z-index: 100;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 16px 36px;
            background: rgba(0, 0, 0, 0.6);
            backdrop-filter: blur(20px);
            border-bottom: 1px solid var(--border-subtle);
        }}

        .brand {{
            font-family: var(--font-serif);
            font-weight: 400;
            font-size: 1.15rem;
            letter-spacing: -0.01em;
            color: #fff;
            text-decoration: none;
            display: flex;
            align-items: center;
            gap: 8px;
        }}

        .brand-sub {{
            font-family: var(--font-sans);
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: var(--accent-cyan);
            background: rgba(56, 189, 248, 0.1);
            border: 1px solid rgba(56, 189, 248, 0.28);
            padding: 3px 9px;
            border-radius: var(--radius-pill);
        }}

        .nav-actions {{
            display: flex;
            align-items: center;
            gap: 12px;
        }}

        /* Pill Buttons matching Intro Page */
        .btn-pill {{
            font-family: var(--font-sans);
            font-size: 0.82rem;
            font-weight: 500;
            color: var(--text-primary);
            background: rgba(255, 255, 255, 0.04);
            border: 1px solid var(--border-card);
            padding: 0.48rem 1.25rem;
            border-radius: var(--radius-pill);
            cursor: pointer;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            transition: var(--transition-smooth);
        }}

        .btn-pill:hover {{
            border-color: rgba(255, 255, 255, 0.4);
            background: rgba(255, 255, 255, 0.09);
            transform: translateY(-1px);
        }}

        .btn-pill.primary {{
            background: rgba(255, 255, 255, 0.12);
            border-color: rgba(255, 255, 255, 0.45);
        }}

        .btn-pill.primary:hover {{
            background: rgba(255, 255, 255, 0.22);
            border-color: rgba(255, 255, 255, 0.7);
        }}

        /* ── Main Container ── */
        .container {{
            max-width: 1240px;
            margin: 0 auto;
            padding: 42px 28px 80px;
            position: relative;
            z-index: 10;
        }}

        /* ── Hero Header ── */
        .hero-section {{
            margin-bottom: 40px;
            animation: fadeUp 0.7s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }}

        .hero-tagline {{
            font-family: var(--font-sans);
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            color: var(--text-muted);
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}

        .hero-title {{
            font-family: var(--font-serif);
            font-weight: 300;
            font-size: clamp(2.2rem, 4.2vw, 3.4rem);
            line-height: 1.18;
            color: #ffffff;
            letter-spacing: -0.015em;
            margin-bottom: 14px;
        }}

        .hero-desc {{
            font-size: 1.05rem;
            color: var(--text-secondary);
            max-width: 780px;
            line-height: 1.6;
            margin-bottom: 22px;
        }}

        .meta-pills-row {{
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 10px;
        }}

        .status-pill {{
            display: inline-flex;
            align-items: center;
            gap: 7px;
            font-size: 0.78rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            padding: 5px 14px;
            border-radius: var(--radius-pill);
        }}

        .status-pulse {{
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background-color: currentColor;
            box-shadow: 0 0 10px currentColor;
            animation: pulseGlow 2s infinite ease-in-out;
        }}

        @keyframes pulseGlow {{
            0%, 100% {{ opacity: 1; transform: scale(1); }}
            50% {{ opacity: 0.4; transform: scale(0.85); }}
        }}

        .info-pill {{
            font-size: 0.8rem;
            color: var(--text-muted);
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid var(--border-subtle);
            padding: 5px 14px;
            border-radius: var(--radius-pill);
            font-family: var(--font-mono);
        }}

        /* ── Executive KPI Cards (Grid) ── */
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            gap: 18px;
            margin-bottom: 46px;
        }}

        .kpi-card {{
            background: var(--bg-card);
            backdrop-filter: blur(16px);
            border: 1px solid var(--border-card);
            border-radius: var(--radius-md);
            padding: 24px;
            box-shadow: var(--shadow-glass);
            transition: var(--transition-smooth);
            position: relative;
            overflow: hidden;
        }}

        .kpi-card::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 2px;
            background: transparent;
            transition: var(--transition-smooth);
        }}

        .kpi-card:hover {{
            background: var(--bg-card-hover);
            border-color: rgba(255, 255, 255, 0.22);
            transform: translateY(-3px);
        }}

        .kpi-card.new::before {{ background: var(--accent-green); }}
        .kpi-card.widened::before {{ background: var(--accent-blue); }}
        .kpi-card.removed::before {{ background: var(--accent-red); }}
        .kpi-card.persistent::before {{ background: var(--accent-cyan); }}

        .kpi-label {{
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: var(--text-muted);
            margin-bottom: 8px;
        }}

        .kpi-value {{
            font-family: var(--font-serif);
            font-size: 2.5rem;
            font-weight: 400;
            line-height: 1.1;
            margin-bottom: 8px;
            letter-spacing: -0.02em;
        }}

        .kpi-subtext {{
            font-size: 0.84rem;
            color: var(--text-secondary);
        }}

        /* ── Report Section Layout ── */
        .report-section {{
            margin-bottom: 46px;
            background: var(--bg-surface);
            backdrop-filter: blur(18px);
            border: 1px solid var(--border-card);
            border-radius: var(--radius-lg);
            padding: 32px 34px;
            box-shadow: var(--shadow-glass);
        }}

        .section-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 22px;
            border-bottom: 1px solid var(--border-subtle);
            padding-bottom: 16px;
        }}

        .section-title-wrap {{
            display: flex;
            align-items: center;
            gap: 12px;
        }}

        .section-num {{
            font-family: var(--font-mono);
            font-size: 0.76rem;
            font-weight: 600;
            color: var(--accent-cyan);
            background: rgba(56, 189, 248, 0.08);
            border: 1px solid rgba(56, 189, 248, 0.22);
            padding: 3px 8px;
            border-radius: var(--radius-sm);
        }}

        .section-title {{
            font-family: var(--font-serif);
            font-size: 1.45rem;
            font-weight: 400;
            letter-spacing: -0.01em;
            color: #ffffff;
        }}

        /* ── Glass Data Tables ── */
        .table-responsive {{
            width: 100%;
            overflow-x: auto;
            border-radius: var(--radius-md);
            border: 1px solid var(--border-subtle);
            background: rgba(0, 0, 0, 0.3);
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            text-align: left;
            font-size: 0.88rem;
        }}

        thead th {{
            background: rgba(255, 255, 255, 0.035);
            color: var(--text-muted);
            font-family: var(--font-sans);
            font-size: 0.74rem;
            font-weight: 600;
            letter-spacing: 0.07em;
            text-transform: uppercase;
            padding: 14px 18px;
            border-bottom: 1px solid var(--border-subtle);
        }}

        tbody td {{
            padding: 14px 18px;
            border-bottom: 1px solid var(--border-subtle);
            color: var(--text-secondary);
        }}

        tbody tr:last-child td {{
            border-bottom: none;
        }}

        tbody tr:hover {{
            background: rgba(255, 255, 255, 0.02);
        }}

        .mono {{
            font-family: var(--font-mono);
            font-size: 0.84rem;
            color: var(--text-primary);
        }}

        .tag {{
            display: inline-block;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            padding: 3px 9px;
            border-radius: var(--radius-pill);
        }}

        .tag-success {{
            color: var(--accent-green);
            background: rgba(74, 222, 128, 0.1);
            border: 1px solid rgba(74, 222, 128, 0.25);
        }}

        .tag-info {{
            color: var(--accent-blue);
            background: rgba(96, 165, 250, 0.1);
            border: 1px solid rgba(96, 165, 250, 0.25);
        }}

        .tag-danger {{
            color: var(--accent-red);
            background: rgba(248, 113, 113, 0.1);
            border: 1px solid rgba(248, 113, 113, 0.25);
        }}

        .tag-warning {{
            color: var(--accent-amber);
            background: rgba(251, 191, 36, 0.1);
            border: 1px solid rgba(251, 191, 36, 0.25);
        }}

        /* ── Mini Cards Grid (Audit) ── */
        .mini-cards-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
            gap: 16px;
        }}

        .mini-card {{
            background: rgba(0, 0, 0, 0.35);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-md);
            padding: 18px 20px;
            transition: var(--transition-smooth);
        }}

        .mini-card:hover {{
            border-color: var(--border-card);
            background: rgba(255, 255, 255, 0.025);
        }}

        .mini-card-title {{
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: var(--text-muted);
            margin-bottom: 6px;
        }}

        .mini-card-val {{
            font-family: var(--font-serif);
            font-size: 1.8rem;
            font-weight: 400;
            color: #ffffff;
            margin-bottom: 4px;
        }}

        .mini-card-sub {{
            font-size: 0.8rem;
            color: var(--text-muted);
        }}

        /* ── Callout Boxes ── */
        .disclosure-box {{
            background: rgba(15, 18, 26, 0.7);
            border: 1px solid rgba(251, 191, 36, 0.25);
            border-left: 4px solid var(--accent-amber);
            border-radius: var(--radius-md);
            padding: 22px 26px;
            margin-top: 10px;
        }}

        .disclosure-title {{
            font-family: var(--font-serif);
            font-size: 1.15rem;
            color: var(--accent-amber);
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}

        .disclosure-list {{
            margin-left: 20px;
            color: var(--text-secondary);
            font-size: 0.88rem;
            line-height: 1.7;
        }}

        .disclosure-list li {{
            margin-bottom: 8px;
        }}

        .disclosure-list li strong {{
            color: #ffffff;
        }}

        /* ── Report Footer ── */
        footer.report-footer {{
            text-align: center;
            padding: 32px 0 20px;
            color: var(--text-muted);
            font-size: 0.8rem;
            border-top: 1px solid var(--border-subtle);
            margin-top: 40px;
        }}

        @keyframes fadeUp {{
            from {{ opacity: 0; transform: translateY(12px); }}
            to   {{ opacity: 1; transform: translateY(0); }}
        }}

        /* ── Print Media Optimization ── */
        @media print {{
            #dot-canvas, nav.top-nav, .nav-actions {{
                display: none !important;
            }}
            body {{
                background: #ffffff !important;
                color: #000000 !important;
                padding: 0 !important;
            }}
            .container {{
                max-width: 100% !important;
                padding: 20px !important;
            }}
            .report-section, .kpi-card, .mini-card {{
                background: #ffffff !important;
                color: #000000 !important;
                border: 1px solid #cccccc !important;
                box-shadow: none !important;
            }}
            .hero-title, .section-title, .kpi-value, .mini-card-val {{
                color: #000000 !important;
            }}
            table, thead th, tbody td {{
                color: #000000 !important;
                border-color: #e0e0e0 !important;
            }}
        }}

        /* ── Light Theme Styles ── */
        body.light-theme {{
            --bg-color: #f8fafc;
            --bg-surface: rgba(255, 255, 255, 0.85);
            --bg-card: rgba(255, 255, 255, 0.95);
            --bg-card-hover: #ffffff;
            --bg-subtle: rgba(0, 0, 0, 0.03);
            
            --border-subtle: rgba(0, 0, 0, 0.08);
            --border-card: rgba(0, 0, 0, 0.12);
            --border-focus: rgba(0, 0, 0, 0.35);
            
            --text-primary: #0f172a;
            --text-secondary: #475569;
            --text-muted: #64748b;
            --shadow-glass: 0 12px 36px -8px rgba(0, 0, 0, 0.08);
        }}

        body.light-theme nav.top-nav {{
            background: rgba(255, 255, 255, 0.8);
            border-bottom: 1px solid rgba(0, 0, 0, 0.08);
        }}

        body.light-theme .brand {{
            color: #0f172a;
        }}

        body.light-theme .btn-pill {{
            background: rgba(0, 0, 0, 0.04);
            border-color: rgba(0, 0, 0, 0.14);
            color: #0f172a;
        }}

        body.light-theme .btn-pill:hover {{
            background: rgba(0, 0, 0, 0.08);
            border-color: rgba(0, 0, 0, 0.35);
        }}

        body.light-theme .hero-title,
        body.light-theme .section-title,
        body.light-theme .kpi-value,
        body.light-theme .mini-card-val,
        body.light-theme .spec-val {{
            color: #0f172a;
        }}

        body.light-theme .report-section,
        body.light-theme .kpi-card,
        body.light-theme .mini-card,
        body.light-theme .matrix-card {{
            background: #ffffff;
            border-color: rgba(0, 0, 0, 0.08);
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.04);
        }}

        body.light-theme .info-pill {{
            background: #f1f5f9;
            border-color: rgba(0, 0, 0, 0.08);
            color: #475569;
        }}

        body.light-theme table thead th {{
            background: #0f172a;
            color: #ffffff;
        }}

        body.light-theme table tbody tr:nth-child(even) td {{
            background: #ffffff;
        }}

        body.light-theme table tbody tr:nth-child(odd) td {{
            background: #f8fafc;
        }}

        body.light-theme table tbody td {{
            border-color: rgba(0, 0, 0, 0.06);
            color: #334155;
        }}

        body.light-theme .email-modal {{
            background: #ffffff;
            border-color: rgba(0, 0, 0, 0.12);
            box-shadow: 0 25px 70px rgba(0, 0, 0, 0.15);
        }}

        body.light-theme .email-modal-title {{
            color: #0f172a;
        }}

        body.light-theme .email-modal input {{
            background: #f1f5f9;
            border-color: rgba(0, 0, 0, 0.12);
            color: #0f172a;
        }}

        body.light-theme .email-modal input:focus {{
            background: #ffffff;
            border-color: #38bdf8;
        }}

        body.light-theme .btn-cancel-modal {{
            background: #f1f5f9;
            border-color: rgba(0, 0, 0, 0.12);
            color: #475569;
        }}

        /* ── Email Modal Overlay ── */
        .email-modal-overlay {{
            display: none;
            position: fixed;
            inset: 0;
            z-index: 9000;
            background: rgba(0,0,0,0.75);
            backdrop-filter: blur(8px);
            align-items: center;
            justify-content: center;
            animation: fadeIn 0.2s ease;
        }}
        .email-modal-overlay.active {{
            display: flex;
        }}
        @keyframes fadeIn {{
            from {{ opacity: 0; }}
            to   {{ opacity: 1; }}
        }}
        .email-modal {{
            background: rgba(13,15,20,0.97);
            border: 1px solid rgba(255,255,255,0.14);
            border-radius: var(--radius-lg);
            padding: 38px 40px 34px;
            width: min(520px, 95vw);
            box-shadow: 0 32px 80px -12px rgba(0,0,0,0.9);
            animation: slideUp 0.28s cubic-bezier(0.16,1,0.3,1);
            position: relative;
        }}
        @keyframes slideUp {{
            from {{ opacity: 0; transform: translateY(24px) scale(0.97); }}
            to   {{ opacity: 1; transform: translateY(0) scale(1); }}
        }}
        .email-modal-close {{
            position: absolute;
            top: 18px; right: 20px;
            background: none;
            border: none;
            color: var(--text-muted);
            font-size: 1.3rem;
            cursor: pointer;
            transition: color 0.18s;
            line-height: 1;
        }}
        .email-modal-close:hover {{ color: #fff; }}
        .email-modal-icon {{
            width: 46px; height: 46px;
            border-radius: 12px;
            background: rgba(56,189,248,0.12);
            border: 1px solid rgba(56,189,248,0.25);
            display: flex; align-items: center; justify-content: center;
            font-size: 1.3rem;
            margin-bottom: 18px;
        }}
        .email-modal h2 {{
            font-family: var(--font-serif);
            font-size: 1.5rem;
            font-weight: 400;
            margin-bottom: 6px;
            letter-spacing: -0.01em;
        }}
        .email-modal-subtitle {{
            font-size: 0.85rem;
            color: var(--text-muted);
            margin-bottom: 28px;
            line-height: 1.5;
        }}
        .email-modal label {{
            display: block;
            font-size: 0.78rem;
            font-weight: 600;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: var(--text-muted);
            margin-bottom: 7px;
            margin-top: 16px;
        }}
        .email-modal input[type=email],
        .email-modal input[type=text] {{
            width: 100%;
            background: rgba(255,255,255,0.04);
            border: 1px solid var(--border-card);
            border-radius: var(--radius-sm);
            color: #fff;
            font-family: var(--font-sans);
            font-size: 0.95rem;
            padding: 11px 14px;
            outline: none;
            transition: border-color 0.2s;
        }}
        .email-modal input:focus {{
            border-color: var(--accent-cyan);
            background: rgba(56,189,248,0.05);
        }}
        .email-modal-check {{
            display: flex;
            align-items: center;
            gap: 10px;
            margin-top: 16px;
            font-size: 0.87rem;
            color: var(--text-secondary);
            cursor: pointer;
        }}
        .email-modal-check input[type=checkbox] {{
            width: 16px; height: 16px;
            accent-color: var(--accent-cyan);
            cursor: pointer;
        }}
        .email-modal-actions {{
            display: flex;
            gap: 10px;
            margin-top: 26px;
        }}
        .btn-send-email {{
            flex: 1;
            background: var(--accent-cyan);
            color: #000;
            font-family: var(--font-sans);
            font-size: 0.9rem;
            font-weight: 600;
            border: none;
            border-radius: var(--radius-pill);
            padding: 12px 20px;
            cursor: pointer;
            transition: opacity 0.2s, transform 0.2s;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
        }}
        .btn-send-email:hover {{ opacity: 0.88; transform: translateY(-1px); }}
        .btn-send-email:disabled {{ opacity: 0.45; cursor: not-allowed; transform: none; }}
        .btn-cancel-modal {{
            background: rgba(255,255,255,0.06);
            color: var(--text-secondary);
            font-family: var(--font-sans);
            font-size: 0.9rem;
            border: 1px solid var(--border-card);
            border-radius: var(--radius-pill);
            padding: 12px 20px;
            cursor: pointer;
            transition: background 0.2s;
        }}
        .btn-cancel-modal:hover {{ background: rgba(255,255,255,0.1); }}
        .email-status-bar {{
            margin-top: 16px;
            padding: 10px 14px;
            border-radius: var(--radius-sm);
            font-size: 0.85rem;
            display: none;
        }}
        .email-status-bar.success {{
            display: flex; align-items: center; gap: 8px;
            background: rgba(74,222,128,0.1);
            border: 1px solid rgba(74,222,128,0.25);
            color: var(--accent-green);
        }}
        .email-status-bar.error {{
            display: flex; align-items: center; gap: 8px;
            background: rgba(248,113,113,0.1);
            border: 1px solid rgba(248,113,113,0.25);
            color: var(--accent-red);
        }}
        .email-status-bar.sending {{
            display: flex; align-items: center; gap: 8px;
            background: rgba(56,189,248,0.07);
            border: 1px solid rgba(56,189,248,0.2);
            color: var(--accent-cyan);
        }}
        .spin {{
            display: inline-block;
            animation: spin 1s linear infinite;
        }}
        @keyframes spin {{
            to {{ transform: rotate(360deg); }}
        }}
    </style>
</head>
<body>

    <!-- Interactive 1:1 Gesso Dot-Grid Canvas Background -->
    <canvas id="dot-canvas" aria-hidden="true"></canvas>

    <!-- Top Global Navigation -->
    <nav class="top-nav">
        <a class="brand" href="/">
            GeoRoadAI
            <span class="brand-sub">Temporal Audit</span>
        </a>
        <div class="nav-actions">
            <button type="button" class="btn-pill" id="themeToggleBtn" aria-label="Toggle theme" style="padding:6px 12px;border-radius:9999px;">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <circle cx="12" cy="12" r="5"></circle>
                <line x1="12" y1="1" x2="12" y2="3"></line>
                <line x1="12" y1="21" x2="12" y2="23"></line>
                <line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line>
                <line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line>
                <line x1="1" y1="12" x2="3" y2="12"></line>
                <line x1="21" y1="12" x2="23" y2="12"></line>
                <line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line>
                <line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line>
              </svg>
            </button>
            <a href="/temporal" class="btn-pill">&larr; Back to Workspace</a>
            <button type="button" id="btn-open-email-modal" class="btn-pill" style="background:rgba(56,189,248,0.12);border-color:rgba(56,189,248,0.3);color:#38bdf8;" onclick="document.getElementById('emailReportModal').classList.add('active')">&#9993; Email Report</button>
            <button type="button" onclick="window.print()" class="btn-pill primary">Print / Save PDF &darr;</button>
        </div>
    </nav>

    <!-- ── Email Report Modal ── -->
    <div class="email-modal-overlay" id="emailReportModal" role="dialog" aria-modal="true" aria-labelledby="emailModalTitle">
        <div class="email-modal">
            <button class="email-modal-close" onclick="closeEmailModal()" aria-label="Close">&times;</button>
            <div class="email-modal-icon">&#9993;</div>
            <h2 id="emailModalTitle">Email This Report</h2>
            <p class="email-modal-subtitle">Send a full PDF copy of this audit report and GIS summary directly to any email address.</p>

            <label for="email-recipient">Recipient Email Address</label>
            <input type="email" id="email-recipient" placeholder="engineer@municipality.gov.in" autocomplete="email" required>

            <label for="email-recipient-name">Recipient Name <span style="opacity:.5;font-weight:400;text-transform:none">(optional)</span></label>
            <input type="text" id="email-recipient-name" placeholder="Dr. A. K. Sharma">

            <label class="email-modal-check" for="email-include-summary">
                <input type="checkbox" id="email-include-summary" checked>
                Include road change summary table in email body
            </label>
            <label class="email-modal-check" for="email-include-pdf">
                <input type="checkbox" id="email-include-pdf" checked>
                Attach full PDF audit report
            </label>

            <div class="email-modal-actions">
                <button type="button" class="btn-cancel-modal" onclick="closeEmailModal()">Cancel</button>
                <button type="button" class="btn-send-email" id="btn-send-email" onclick="sendReportEmail()">
                    <span id="send-btn-icon">&#9993;</span>
                    <span id="send-btn-text">Send Report</span>
                </button>
            </div>
            <div class="email-status-bar" id="email-status-bar"></div>
        </div>
    </div>

    <!-- Main Content Container -->
    <div class="container">
        
        <!-- Hero Header -->
        <header class="hero-section">
            <div class="hero-tagline">
                <span>Civil Infrastructure Intelligence</span>
                <span>&bull;</span>
                <span>Module 03 Bitemporal Pipeline</span>
            </div>
            <h1 class="hero-title">Temporal Road Change & Width Verification</h1>
            <p class="hero-desc">
                High-precision photogrammetric change classification, sub-pixel co-registration audit, and physical width verification (Threshold: &ge; {target_width_m} m / 20 ft).
            </p>
            
            <div class="meta-pills-row">
                <span class="status-pill" style="background: {reg_badge_bg}; color: {reg_color}; border: 1px solid {reg_badge_border};">
                    <span class="status-pulse"></span>
                    {reg_report.status.value}
                </span>
                <span class="info-pill">GSD Resolution: {before_meta.gsd.average_gsd_m:.3f} m/px</span>
                <span class="info-pill">EPSG: {before_meta.crs_epsg if before_meta.crs_epsg else 'Projected Local'}</span>
                <span class="info-pill">Generated: {timestamp_str}</span>
            </div>
        </header>

        <!-- Executive KPI Cards -->
        <div class="kpi-grid">
            <div class="kpi-card new">
                <div class="kpi-label">New Roads Detected</div>
                <div class="kpi-value" style="color: var(--accent-green);">{change_summary.new_roads_length_km:.2f} km</div>
                <div class="kpi-subtext">{change_summary.new_road_count} contiguous segments (&ge; {target_width_m} m width)</div>
            </div>
            
            <div class="kpi-card widened">
                <div class="kpi-label">Widened Road Corridors</div>
                <div class="kpi-value" style="color: var(--accent-blue);">{change_summary.widened_roads_length_km:.2f} km</div>
                <div class="kpi-subtext">{change_summary.widened_road_count} segments expanded by &ge; 1.5 m</div>
            </div>
            
            <div class="kpi-card removed">
                <div class="kpi-label">Verified Removed Roads</div>
                <div class="kpi-value" style="color: var(--accent-red);">{change_summary.removed_roads_length_km:.2f} km</div>
                <div class="kpi-subtext">{change_summary.removed_road_count} confirmed removed (cloud & shadow free)</div>
            </div>
            
            <div class="kpi-card persistent">
                <div class="kpi-label">Persistent Baseline Roads</div>
                <div class="kpi-value" style="color: var(--text-primary);">{change_summary.unchanged_roads_length_km:.2f} km</div>
                <div class="kpi-subtext">{change_summary.unchanged_road_count} unchanged topological road segments</div>
            </div>
        </div>

        <!-- Section 1: GSD Resolvability -->
        <section class="report-section">
            <div class="section-header">
                <div class="section-title-wrap">
                    <span class="section-num">01</span>
                    <h2 class="section-title">Ground Sample Distance (GSD) & Resolvability Audit</h2>
                </div>
                <span class="tag tag-success">Photogrammetric Verification</span>
            </div>
            
            <div class="table-responsive">
                <table>
                    <thead>
                        <tr>
                            <th>Acquisition Date</th>
                            <th>Source Filename</th>
                            <th>CRS / EPSG</th>
                            <th>Metric GSD</th>
                            <th>Pixels across 20-ft Road</th>
                            <th>Feasibility Rating</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><strong style="color: #ffffff;">BEFORE (T1)</strong></td>
                            <td class="mono">{before_meta.filename}</td>
                            <td class="mono">EPSG:{before_meta.crs_epsg if before_meta.crs_epsg else 'Projected'}</td>
                            <td class="mono">{before_meta.gsd.average_gsd_m:.3f} m/px</td>
                            <td><strong class="mono">{before_meta.gsd.road_pixels_average:.2f} px</strong></td>
                            <td><span class="tag tag-success">{before_meta.gsd.feasibility.value}</span></td>
                        </tr>
                        <tr>
                            <td><strong style="color: #ffffff;">AFTER (T2)</strong></td>
                            <td class="mono">{after_meta.filename}</td>
                            <td class="mono">EPSG:{after_meta.crs_epsg if after_meta.crs_epsg else 'Projected'}</td>
                            <td class="mono">{after_meta.gsd.average_gsd_m:.3f} m/px</td>
                            <td><strong class="mono">{after_meta.gsd.road_pixels_average:.2f} px</strong></td>
                            <td><span class="tag tag-success">{after_meta.gsd.feasibility.value}</span></td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </section>

        <!-- Section 2: Photogrammetric Co-Registration & Quality -->
        <section class="report-section">
            <div class="section-header">
                <div class="section-title-wrap">
                    <span class="section-num">02</span>
                    <h2 class="section-title">Photogrammetric Co-Registration & Radiometric Audit</h2>
                </div>
                <span class="tag tag-info">Sub-Pixel Alignment</span>
            </div>
            
            <div class="mini-cards-grid">
                <div class="mini-card">
                    <div class="mini-card-title">Co-Registration RMSE</div>
                    <div class="mini-card-val mono">{reg_report.rmse_pixels:.2f} <span style="font-size: 1rem; color: var(--text-muted);">px</span></div>
                    <div class="mini-card-sub">{reg_report.rmse_meters:.2f} ground meters &bull; {reg_report.inlier_count} RANSAC inliers</div>
                </div>
                
                <div class="mini-card">
                    <div class="mini-card-title">Invariant Patch NCC</div>
                    <div class="mini-card-val mono">{reg_report.mean_ncc_score:.2f}</div>
                    <div class="mini-card-sub">Structural cross-correlation across stable surfaces</div>
                </div>
                
                <div class="mini-card">
                    <div class="mini-card-title">T1 Baseline Radiometry</div>
                    <div class="mini-card-val" style="color: {q_b_color};">{quality_before.overall_quality}</div>
                    <div class="mini-card-sub">Cloud: {quality_before.cloud_percentage:.1f}% &bull; Blur score: {quality_before.blur_score:.1f}</div>
                </div>
                
                <div class="mini-card">
                    <div class="mini-card-title">T2 Update Radiometry</div>
                    <div class="mini-card-val" style="color: {q_a_color};">{quality_after.overall_quality}</div>
                    <div class="mini-card-sub">Cloud: {quality_after.cloud_percentage:.1f}% &bull; Blur score: {quality_after.blur_score:.1f}</div>
                </div>
            </div>
        </section>

        <!-- Section 3: Topological Road Network Metrics -->
        <section class="report-section">
            <div class="section-header">
                <div class="section-title-wrap">
                    <span class="section-num">03</span>
                    <h2 class="section-title">Topological Road Network Change Breakdown</h2>
                </div>
                <span class="tag tag-info">Stage 8 Classification</span>
            </div>
            
            <div class="table-responsive">
                <table>
                    <thead>
                        <tr>
                            <th>Change Category</th>
                            <th>Total Length</th>
                            <th>Segment Count</th>
                            <th>Mean Width</th>
                            <th>Acceptance Status</th>
                            <th>Photogrammetric Validation Summary</th>
                        </tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td><span class="tag tag-success">NEW_ROAD</span></td>
                            <td class="mono"><strong>{change_summary.new_roads_length_km:.2f} km</strong></td>
                            <td class="mono">{change_summary.new_road_count}</td>
                            <td class="mono">&ge; {target_width_m} m</td>
                            <td><span class="tag tag-success">CONFIRMED</span></td>
                            <td>Road surface validated present in T2; absent in T1 (valid baseline)</td>
                        </tr>
                        <tr>
                            <td><span class="tag tag-info">ROAD_WIDENING</span></td>
                            <td class="mono"><strong>{change_summary.widened_roads_length_km:.2f} km</strong></td>
                            <td class="mono">{change_summary.widened_road_count}</td>
                            <td class="mono">&ge; {target_width_m} m</td>
                            <td><span class="tag tag-info">CONFIRMED</span></td>
                            <td>Width delta &Delta;W &ge; 1.5 m on persistent centerline alignment</td>
                        </tr>
                        <tr>
                            <td><span class="tag tag-danger">REMOVED_ROAD</span></td>
                            <td class="mono"><strong>{change_summary.removed_roads_length_km:.2f} km</strong></td>
                            <td class="mono">{change_summary.removed_road_count}</td>
                            <td class="mono">0.0 m</td>
                            <td><span class="tag tag-danger">CONFIRMED</span></td>
                            <td>Road surface removed; verified cloud-free and shadow-free in T2</td>
                        </tr>
                        <tr>
                            <td><span class="tag tag-warning">OCCLUDED / UNCERTAIN</span></td>
                            <td class="mono"><strong>{change_summary.occluded_length_km + change_summary.uncertain_length_km:.2f} km</strong></td>
                            <td class="mono">-</td>
                            <td class="mono">-</td>
                            <td><span class="tag tag-warning">UNCERTAIN</span></td>
                            <td>Underlying road obscured by tree canopy foliage or dynamic cloud shadow</td>
                        </tr>
                        <tr>
                            <td><span class="tag" style="color: var(--text-muted); background: rgba(255,255,255,0.05);">UNCHANGED</span></td>
                            <td class="mono"><strong>{change_summary.unchanged_roads_length_km:.2f} km</strong></td>
                            <td class="mono">{change_summary.unchanged_road_count}</td>
                            <td class="mono">Persistent</td>
                            <td><span class="tag tag-success">CONFIRMED</span></td>
                            <td>Centerline distance &le; 3.5 m; width unchanged within variance bounds</td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </section>

        <!-- Section 4: Limitations & Disclosures -->
        <section class="report-section">
            <div class="section-header">
                <div class="section-title-wrap">
                    <span class="section-num">04</span>
                    <h2 class="section-title">Scientific Limitations & Engineering Disclosures</h2>
                </div>
                <span class="tag tag-warning">Mandatory Disclosure</span>
            </div>
            
            <div class="disclosure-box">
                <div class="disclosure-title">
                    <span>&#9888;</span>
                    Photogrammetric Physics & Integrity Disclosures
                </div>
                <ol class="disclosure-list">
                    <li><strong>GSD Resolvability Constraint</strong>: A 20-ft (6.096 m) civil road cannot be reliably measured when GSD &gt; 1.5 m. Physical width estimates carry higher boundary variance in lower-resolution imagery.</li>
                    <li><strong>No Super-Resolution Hallucinations</strong>: Image enhancement techniques do not create genuine sensor ground truth. Width calculations strictly rely on photogrammetric scaling.</li>
                    <li><strong>Occlusion vs. Removal Disentanglement</strong>: Tree canopies, seasonal foliage, and cloud shadows are explicitly masked as OCCLUDED rather than falsely categorized as removed infrastructure.</li>
                    <li><strong>Co-Registration Dependency</strong>: Change detection precision is sensitive to misregistration. When tie-point RMSE exceeds 1.5 pixels, changes are marked UNCERTAIN to prevent false boundary alarms.</li>
                    <li><strong>Research Prototype Scope</strong>: This report reflects execution of the GeoRoadAI research pipeline. Full municipal validation requires ground-truth GIS surveyor vector comparison.</li>
                </ol>
            </div>
        </section>

        <!-- Footer -->
        <footer class="report-footer">
            GeoRoadAI Temporal Road Change Detection &bull; Automated Photogrammetric Engineering Report &bull; Generated via Module 3 Pipeline
        </footer>

    </div>

    <!-- Interactive Dot-Grid Canvas Animation Logic (1:1 Gesso) -->
    <script>
      (function () {{
        const canvas = document.getElementById('dot-canvas');
        if (!canvas) return;
        const ctx = canvas.getContext('2d');

        const GAP          = 28;
        const BASE_R       = 1.1;
        const BASE_ALPHA   = 0.20;
        const HOVER_RADIUS = 140;
        const MAX_PUSH     = 16;
        const PEAK_ALPHA   = 0.35;
        const PEAK_R       = 2.0;
        const LERP_OFFSET  = 0.18;
        const LERP_R       = 0.20;

        let dpr = 1;
        let W = 0;
        let H = 0;
        let cols = 0;
        let rows = 0;
        let dots = [];
        let mouse = {{ x: -9999, y: -9999 }};
        let raf = null;
        let reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

        function buildGrid() {{
          dpr = Math.min(window.devicePixelRatio || 1, 2);
          W = window.innerWidth;
          H = window.innerHeight;

          canvas.width = Math.round(W * dpr);
          canvas.height = Math.round(H * dpr);
          canvas.style.width = W + 'px';
          canvas.style.height = H + 'px';
          ctx.scale(dpr, dpr);

          cols = Math.ceil(W / GAP) + 1;
          rows = Math.ceil(H / GAP) + 1;
          const offX = (W - (cols - 1) * GAP) / 2;
          const offY = (H - (rows - 1) * GAP) / 2;

          dots = [];
          for (let c = 0; c < cols; c++) {{
            for (let r = 0; r < rows; r++) {{
              const ox = offX + c * GAP;
              const oy = offY + r * GAP;
              dots.push({{
                ox, oy, cx: ox, cy: oy, cr: BASE_R,
              }});
            }}
          }}
        }}

        function draw() {{
          ctx.clearRect(0, 0, W, H);

          const mx = mouse.x;
          const my = mouse.y;
          const hrSq = HOVER_RADIUS * HOVER_RADIUS;

          for (let i = 0; i < dots.length; i++) {{
            const d = dots[i];
            const dx = d.ox - mx;
            const dy = d.oy - my;
            const distSq = dx * dx + dy * dy;

            let targetX = d.ox;
            let targetY = d.oy;
            let targetR = BASE_R;
            let alpha = BASE_ALPHA;

            if (distSq < hrSq && distSq > 0) {{
              const dist = Math.sqrt(distSq);
              const factor = 1 - dist / HOVER_RADIUS;
              const push = factor * MAX_PUSH;

              targetX = d.ox + (dx / dist) * push;
              targetY = d.oy + (dy / dist) * push;
              targetR = BASE_R + factor * (PEAK_R - BASE_R);
              alpha = BASE_ALPHA + factor * (PEAK_ALPHA - BASE_ALPHA);
            }}

            d.cx += (targetX - d.cx) * LERP_OFFSET;
            d.cy += (targetY - d.cy) * LERP_OFFSET;
            d.cr += (targetR - d.cr) * LERP_R;

            ctx.beginPath();
            ctx.arc(d.cx, d.cy, Math.max(0.1, d.cr), 0, Math.PI * 2);
            const isLight = document.body.classList.contains('light-theme');
            ctx.fillStyle = isLight ? `rgba(15,23,42,${{alpha.toFixed(3)}})` : `rgba(255,255,255,${{alpha.toFixed(3)}})`;
            ctx.fill();
          }}
          raf = requestAnimationFrame(draw);
        }}

        function drawStatic() {{
          ctx.clearRect(0, 0, W, H);
          const isLight = document.body.classList.contains('light-theme');
          for (let i = 0; i < dots.length; i++) {{
            const d = dots[i];
            ctx.beginPath();
            ctx.arc(d.ox, d.oy, BASE_R, 0, Math.PI * 2);
            ctx.fillStyle = isLight ? `rgba(15,23,42,${{BASE_ALPHA}})` : `rgba(255,255,255,${{BASE_ALPHA}})`;
            ctx.fill();
          }}
        }}

        function onPointerMove(e) {{
          mouse.x = e.clientX;
          mouse.y = e.clientY;
        }}
        function onPointerLeave() {{
          mouse.x = -9999;
          mouse.y = -9999;
        }}

        /* ── Theme Management ── */
        const STORAGE_KEY = 'road_theme';
        function applyTheme(theme) {{
          const btn = document.getElementById('themeToggleBtn');
          if (theme === 'light') {{
            document.body.classList.remove('dark-theme');
            document.body.classList.add('light-theme');
            localStorage.setItem(STORAGE_KEY, 'light');
            if (btn) {{
              btn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>';
              btn.title = "Switch to Dark Mode";
            }}
          }} else {{
            document.body.classList.remove('light-theme');
            document.body.classList.add('dark-theme');
            localStorage.setItem(STORAGE_KEY, 'dark');
            if (btn) {{
              btn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"></circle><line x1="12" y1="1" x2="12" y2="3"></line><line x1="12" y1="21" x2="12" y2="23"></line><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"></line><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"></line><line x1="1" y1="12" x2="3" y2="12"></line><line x1="21" y1="12" x2="23" y2="12"></line><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"></line><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"></line></svg>';
              btn.title = "Switch to Light Mode";
            }}
          }}
        }}

        applyTheme(localStorage.getItem(STORAGE_KEY) || 'dark');
        const themeToggleBtn = document.getElementById('themeToggleBtn');
        if (themeToggleBtn) {{
          themeToggleBtn.addEventListener('click', () => {{
            const isLight = document.body.classList.contains('light-theme');
            applyTheme(isLight ? 'dark' : 'light');
          }});
        }}

        let resizeTimer;
        function onResize() {{
          clearTimeout(resizeTimer);
          resizeTimer = setTimeout(() => {{
            if (raf) cancelAnimationFrame(raf);
            ctx.setTransform(1, 0, 0, 1, 0, 0);
            buildGrid();
            if (reduceMotion) {{ drawStatic(); }}
            else {{ raf = requestAnimationFrame(draw); }}
          }}, 120);
        }}

        buildGrid();
        if (reduceMotion) {{
          drawStatic();
        }} else {{
          raf = requestAnimationFrame(draw);
          window.addEventListener('pointermove', onPointerMove, {{ passive: true }});
          window.addEventListener('pointerleave', onPointerLeave);
        }}
        window.addEventListener('resize', onResize);
      }})();
    </script>

    <!-- ── Email Report Modal Logic ── -->
    <script>
      // Close modal helpers
      function closeEmailModal() {{
        document.getElementById('emailReportModal').classList.remove('active');
        const bar = document.getElementById('email-status-bar');
        bar.className = 'email-status-bar';
        bar.innerHTML = '';
        document.getElementById('btn-send-email').disabled = false;
        document.getElementById('send-btn-icon').textContent = '\u2709';
        document.getElementById('send-btn-text').textContent = 'Send Report';
      }}

      // Close on overlay click
      document.getElementById('emailReportModal').addEventListener('click', function(e) {{
        if (e.target === this) closeEmailModal();
      }});

      // Close on Escape key
      document.addEventListener('keydown', function(e) {{
        if (e.key === 'Escape') closeEmailModal();
      }});

      // Collect report summary data embedded in the page
      const _reportSummary = {{
        newRoadsKm: {change_summary.new_roads_length_km:.4f},
        widenedRoadsKm: {change_summary.widened_roads_length_km:.4f},
        removedRoadsKm: {change_summary.removed_roads_length_km:.4f},
        unchangedRoadsKm: {change_summary.unchanged_roads_length_km:.4f},
        newRoadCount: {change_summary.new_road_count},
        widenedRoadCount: {change_summary.widened_road_count},
        removedRoadCount: {change_summary.removed_road_count},
        unchangedRoadCount: {change_summary.unchanged_road_count},
        overallConfidence: {change_summary.overall_confidence:.3f},
        gsdBefore: {before_meta.gsd.average_gsd_m:.4f},
        gsdAfter: {after_meta.gsd.average_gsd_m:.4f},
        registrationStatus: "{reg_report.status.value}",
        rmseMeters: {reg_report.rmse_meters:.4f},
        nccScore: {reg_report.mean_ncc_score:.3f},
        compatScore: {compat_report.compatibility_score:.1f},
        targetWidthM: {target_width_m},
        generatedAt: "{timestamp_str}",
        beforeFile: "{before_meta.filename}",
        afterFile: "{after_meta.filename}"
      }};

      // Get the current report HTML path from URL
      const _reportHtmlPath = window.location.pathname;

      async function sendReportEmail() {{
        const email = document.getElementById('email-recipient').value.trim();
        const name = document.getElementById('email-recipient-name').value.trim();
        const includeSummary = document.getElementById('email-include-summary').checked;
        const includePdf = document.getElementById('email-include-pdf').checked;
        const bar = document.getElementById('email-status-bar');
        const btn = document.getElementById('btn-send-email');
        const btnIcon = document.getElementById('send-btn-icon');
        const btnText = document.getElementById('send-btn-text');

        if (!email) {{
          bar.className = 'email-status-bar error';
          bar.innerHTML = '&#9888; Please enter a recipient email address.';
          return;
        }}

        // Simple email validation
        const emailRe = /^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/;
        if (!emailRe.test(email)) {{
          bar.className = 'email-status-bar error';
          bar.innerHTML = '&#9888; Please enter a valid email address.';
          return;
        }}

        // Show sending state
        btn.disabled = true;
        btnIcon.innerHTML = '<span class="spin">&#8635;</span>';
        btnText.textContent = 'Sending...';
        bar.className = 'email-status-bar sending';
        bar.innerHTML = '<span class="spin">&#8635;</span> Generating PDF and dispatching email...';

        try {{
          const response = await fetch('/api/email/send-temporal-report', {{
            method: 'POST',
            headers: {{ 'Content-Type': 'application/json' }},
            body: JSON.stringify({{
              toEmail: email,
              toName: name || 'GIS Analyst',
              summary: _reportSummary,
              includeSummary: includeSummary,
              includePdf: includePdf,
              reportHtmlPath: _reportHtmlPath
            }})
          }});

          const data = await response.json();

          if (data.success) {{
            bar.className = 'email-status-bar success';
            bar.innerHTML = '&#10003; Report dispatched to <strong>' + email + '</strong>! Message ID: <code style="font-size:0.78rem;opacity:0.7">' + (data.messageId || 'mock') + '</code>';
            btnIcon.textContent = '\u2713';
            btnText.textContent = 'Sent!';
            btn.style.background = '#4ade80';
          }} else {{
            throw new Error(data.error || 'Unknown error from server');
          }}
        }} catch (err) {{
          bar.className = 'email-status-bar error';
          bar.innerHTML = '&#9888; Failed to send: ' + err.message;
          btn.disabled = false;
          btnIcon.textContent = '\u2709';
          btnText.textContent = 'Retry';
          btn.style.background = '';
        }}
      }}
    </script>
</body>
</html>
"""

    with open(out_p, "w", encoding="utf-8") as f:
        f.write(html_content)

    return out_p
