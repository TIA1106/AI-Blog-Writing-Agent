
import streamlit as st
from main import generate_blog
import io
import re
import html

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Preformatted,
    HRFlowable
)
def create_pdf(blog):

    buffer = io.BytesIO()

    pdf = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.7 * inch,
        leftMargin=0.7 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "BlogTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=28,
        textColor=colors.HexColor("#76549E"),
        spaceAfter=18
    )

    heading_style = ParagraphStyle(
        "BlogHeading",
        parent=styles["Heading2"],
        fontSize=16,
        leading=21,
        textColor=colors.HexColor("#8060A5"),
        spaceBefore=14,
        spaceAfter=8
    )

    body_style = ParagraphStyle(
        "BlogBody",
        parent=styles["BodyText"],
        fontSize=10,
        leading=16,
        textColor=colors.HexColor("#393344"),
        spaceAfter=9
    )

    code_style = ParagraphStyle(
        "BlogCode",
        parent=styles["Code"],
        fontName="Courier",
        fontSize=8,
        leading=11,
        backColor=colors.HexColor("#F0EAF7"),
        borderPadding=8,
        spaceBefore=6,
        spaceAfter=10
    )

    story = []
    code_lines = []
    inside_code = False

    for line in blog.splitlines():

        stripped = line.strip()

        # Detect code blocks
        if stripped.startswith("```"):

            if inside_code:
                story.append(
                    Preformatted(
                        "\n".join(code_lines),
                        code_style
                    )
                )
                code_lines = []
                inside_code = False
            else:
                inside_code = True

            continue

        if inside_code:
            code_lines.append(line)
            continue

        if not stripped:
            story.append(Spacer(1, 5))
            continue

        if stripped == "---":
            story.append(
                HRFlowable(
                    width="100%",
                    color=colors.HexColor("#D9C9EB"),
                    spaceBefore=8,
                    spaceAfter=12
                )
            )
            continue

        # Remove Markdown syntax that ReportLab does not understand
        safe_text = html.escape(stripped)

        # Basic Markdown bold and italic support
        safe_text = re.sub(
            r"\*\*(.*?)\*\*",
            r"<b>\1</b>",
            safe_text
        )

        safe_text = re.sub(
            r"\*(.*?)\*",
            r"<i>\1</i>",
            safe_text
        )

        if stripped.startswith("# "):
            story.append(
                Paragraph(safe_text[2:], title_style)
            )

        elif stripped.startswith("## ") or stripped.startswith("### "):
            heading_text = re.sub(r"^#{2,3}\s+", "", safe_text)
            story.append(
                Paragraph(heading_text, heading_style)
            )

        elif stripped.startswith(("- ", "* ")):
            story.append(
                Paragraph("• " + safe_text[2:], body_style)
            )

        elif re.match(r"^\d+\.\s", stripped):
            story.append(
                Paragraph(safe_text, body_style)
            )

        else:
            story.append(
                Paragraph(safe_text, body_style)
            )

    # Handle an unfinished code block safely
    if code_lines:
        story.append(
            Preformatted("\n".join(code_lines), code_style)
        )

    pdf.build(story)

    buffer.seek(0)
    return buffer.getvalue()
st.set_page_config(
    page_title="The Blog Lab",
    page_icon="✦",
    layout="wide"
)


# ---------------- CUSTOM STYLING ----------------

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Fredoka:wght@400;500;600;700&display=swap');

.stApp {
    background:
        radial-gradient(circle at 10% 10%, #f4eaff 0%, transparent 35%),
        radial-gradient(circle at 90% 20%, #e3d6f7 0%, transparent 30%),
        linear-gradient(135deg, #faf7ff, #eee5fa, #f8f5fc);
    color: #55466d;
    font-family: 'DM Sans', sans-serif;
}

.block-container {
    max-width: 1100px;
    padding-top: 2rem;
    padding-bottom: 4rem;
}

h1, h2, h3 {
    font-family: 'Fredoka', sans-serif !important;
    color: #7959a8 !important;
}

p, label {
    color: #685879;
}

/* Hide Streamlit branding */
#MainMenu, footer, header {
    visibility: hidden;
}

/* Main hero card */
.hero {
    position: relative;
    overflow: hidden;
    background: linear-gradient(
        130deg,
        rgba(255,255,255,0.94),
        rgba(237,224,255,0.94),
        rgba(248,245,255,0.96)
    );
    border: 1px solid #d9c9ee;
    border-radius: 30px;
    padding: 42px 38px;
    box-shadow: 0 15px 45px rgba(133, 105, 171, 0.14);
}

.hero::after {
    content: "✧";
    position: absolute;
    right: 30px;
    top: 8px;
    font-size: 100px;
    color: rgba(178, 151, 218, 0.22);
}

.hero-tag {
    display: inline-block;
    background: #e8dcf8;
    color: #7959a8;
    border: 1px solid #d7c4ef;
    border-radius: 30px;
    padding: 7px 15px;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 1.5px;
}

.hero-title {
    font-family: 'Fredoka', sans-serif;
    font-size: clamp(38px, 6vw, 64px);
    line-height: 1.05;
    color: #7959a8;
    margin-top: 20px;
    margin-bottom: 12px;
}

.hero-subtitle {
    font-size: 16px;
    color: #83738f;
    max-width: 580px;
    line-height: 1.8;
}

/* Silver shimmer divider */
.shimmer {
    height: 3px;
    border-radius: 10px;
    background: linear-gradient(
        90deg,
        transparent,
        #c8b5e4,
        #ffffff,
        #b9b8c8,
        #d9c6f2,
        transparent
    );
    background-size: 200% 100%;
    animation: shimmer 4s linear infinite;
    margin: 25px 0;
}

@keyframes shimmer {
    0% { background-position: 200% 0; }
    100% { background-position: -200% 0; }
}

/* Input */
div[data-baseweb="input"] {
    background: #ffffff !important;
    border: 1px solid #d8c8eb !important;
    border-radius: 15px !important;
}

div[data-baseweb="input"]:focus-within {
    border-color: #a98bd5 !important;
    box-shadow: 0 0 0 3px #eadffc !important;
}

/* Generate button */
.stButton > button {
    background: linear-gradient(
        115deg,
        #a98bd5,
        #c2a9e7,
        #9474c5
    );
    color: white !important;
    border: 1px solid #cbb5e7;
    border-radius: 16px;
    padding: 13px 25px;
    font-family: 'Fredoka', sans-serif;
    font-size: 18px;
    font-weight: 600;
    box-shadow: 0 7px 18px rgba(137, 103, 185, 0.23);
    transition: all 0.2s ease;
}

.stButton > button:hover {
    transform: translateY(-3px);
    box-shadow: 0 12px 25px rgba(137, 103, 185, 0.3);
}

/* Download button */
.stDownloadButton > button {
    background: #eee6f8;
    color: #76569f !important;
    border: 1px solid #d4c2e9;
    border-radius: 14px;
    font-weight: 700;
}

/* Blog output card */
.blog-card {
    background: rgba(255,255,255,0.85);
    border: 1px solid #dfd1ef;
    border-radius: 24px;
    padding: 30px;
    box-shadow: 0 10px 35px rgba(123, 95, 158, 0.10);
}

/* Small decorative label */
.section-label {
    color: #9a7bc2;
    font-size: 12px;
    font-weight: 800;
    letter-spacing: 2px;
    text-transform: uppercase;
}

/* Mascot */
.mascot {
    width: 150px;
    max-width: 100%;
    height: auto;
    filter: drop-shadow(0 10px 10px rgba(117, 85, 156, 0.16));
}
/* Generated blog reading area */
/* Baby pink article reading panel */
.st-key-blog_preview {
    background: linear-gradient(
        135deg,
        #FFF3F5 0%,
        #FCE8ED 50%,
        #FFF6F7 100%
    ) !important;

    border: 1px solid #F0CAD5 !important;
    border-radius: 24px;
    padding: 30px 34px;
    box-shadow: 0 10px 30px rgba(190, 120, 145, 0.10);
}

.st-key-blog_preview p {
    color: #55434B;
    line-height: 1.9;
    font-size: 15px;
}

.st-key-blog_preview h1,
.st-key-blog_preview h2,
.st-key-blog_preview h3 {
    color: #A65F7B !important;
}

.st-key-blog_preview pre {
    background: #F8DFE7 !important;
    border: 1px solid #EBC6D3;
    border-radius: 12px;
}

.st-key-blog_preview code {
    color: #99536F;
}
/* Mobile */
@media (max-width: 650px) {
    .hero {
        padding: 28px 22px;
    }
    .hero-title {
        font-size: 42px;
    }
}

</style>
""", unsafe_allow_html=True)



# ---------------- HERO SECTION ----------------

st.html("""
<div class="hero">

    <div class="hero-tag">
        THE LITTLE BLOG LAB · EST. 2026
    </div>

    <div class="hero-title">
        Ideas go in.<br>
        Magic comes out.
    </div>

    <div class="hero-subtitle">
        Your tiny creative writing laboratory.
        We research, plan and build wonderfully detailed
        blogs while you sit back and supervise the chaos.
    </div>

    <div class="shimmer"></div>

    <div style="font-size:13px; color:#967fae; font-weight:600;">
        RESEARCH ✦ STRUCTURE ✦ WRITE ✦ POLISH
    </div>

</div>
""")




# ---------------- CLIPART ----------------

import streamlit.components.v1 as components

st.html("""
<div style="
    display:flex;
    justify-content:center;
    align-items:center;
    padding:10px;
">
<svg viewBox="0 0 180 155"
     width="180"
     height="155"
     xmlns="http://www.w3.org/2000/svg">

<path d="M25 26 L29 37 L40 41 L29 45 L25 56 L21 45 L10 41 L21 37Z"
      fill="#c7afe9"/>

<path d="M148 18 L152 28 L162 32 L152 36 L148 46 L144 36 L134 32 L144 28Z"
      fill="#d3c3e9"/>

<circle cx="40" cy="94" r="4" fill="#c9b4e4"/>
<circle cx="150" cy="90" r="4" fill="#c9b4e4"/>

<g transform="rotate(-13 90 78)">
<rect x="62" y="23" width="56" height="105"
      rx="14" fill="#c6afe8" stroke="#9b7bc5" stroke-width="3"/>

<rect x="70" y="29" width="40" height="89"
      rx="9" fill="#e8dcf8"/>

<rect x="62" y="23" width="56" height="17"
      rx="7" fill="#d8d8e3" stroke="#aaa9bb" stroke-width="2"/>

<path d="M62 126 L90 151 L118 126Z"
      fill="#d9c6ed" stroke="#9b7bc5" stroke-width="3"/>

<path d="M82 143 L90 151 L98 143Z" fill="#8e70b7"/>

<circle cx="81" cy="76" r="5" fill="#5e4c70"/>
<circle cx="101" cy="76" r="5" fill="#5e4c70"/>

<circle cx="83" cy="74" r="1.5" fill="white"/>
<circle cx="103" cy="74" r="1.5" fill="white"/>

<path d="M81 91 Q91 102 102 90"
      fill="none" stroke="#76578e"
      stroke-width="3" stroke-linecap="round"/>

<circle cx="72" cy="88" r="5" fill="#e8a9c7" opacity=".8"/>
<circle cx="110" cy="88" r="5" fill="#e8a9c7" opacity=".8"/>
</g>

<path d="M135 111 L139 121 L149 125 L139 129 L135 139 L131 129 L121 125 L131 121Z"
      fill="#b69bdc"/>

</svg>
</div>
""")



# ---------------- INPUT SECTION ----------------

st.markdown('<div class="section-label">01 — YOUR BIG IDEA</div>',
            unsafe_allow_html=True)

st.markdown("### What are we writing today?")

topic = st.text_input(
    "Blog topic",
    placeholder="e.g. How Large Language Models Actually Work...",
    label_visibility="collapsed"
)

st.markdown("")

generate = st.button(
    "Let's make a blog ✦",
    use_container_width=True
)


# ---------------- GENERATION ----------------

if generate:

    if not topic.strip():
        st.warning("Psst... give the little lab a topic first!")

    else:

        with st.spinner(
            "The tiny researchers are working... please don't disturb them."
        ):

            try:
                blog = generate_blog(topic)

                st.session_state["generated_blog"] = blog
                st.session_state["blog_topic"] = topic

                st.success("The blog is ready. The lab has delivered!")

            except Exception as error:
                st.error(f"Something went wrong: {error}")


# ---------------- OUTPUT ----------------

if "generated_blog" in st.session_state:

    blog = st.session_state["generated_blog"]

    st.markdown(
        '<div class="shimmer"></div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="section-label">02 — YOUR MASTERPIECE</div>',
        unsafe_allow_html=True
    )

    st.markdown("### Fresh out of the lab")

    # Blog reading panel
    with st.container(border=True, key="blog_preview"):
        st.markdown(blog)

    st.markdown("")

    # Generate PDF
    pdf_file = create_pdf(blog)

    # Two download options
    col1, col2 = st.columns(2)

    with col1:
        st.download_button(
            label="Download Markdown ✦",
            data=blog,
            file_name="generated_blog.md",
            mime="text/markdown",
            use_container_width=True
        )

    with col2:
        st.download_button(
            label="Download PDF ✦",
            data=pdf_file,
            file_name="generated_blog.pdf",
            mime="application/pdf",
            use_container_width=True
        )


# ---------------- FOOTER ----------------

st.markdown("""
<div style="
    text-align:center;
    padding:35px 0 10px;
    color:#a18bb9;
    font-size:12px;
">
    MADE WITH A LITTLE CHAOS AND A LOT OF LAVENDER ✦
    <br>
    THE LITTLE BLOG LAB · 2026
</div>
""", unsafe_allow_html=True)
