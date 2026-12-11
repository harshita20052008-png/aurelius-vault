import streamlit as st
import re, io, zipfile, hashlib, sqlite3, smtplib, urllib.request, urllib.parse
import pandas as pd
from email.message import EmailMessage
from datetime import datetime
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from PIL import Image

BRAND_NAME = "AURELIUS VAULT"
TAGLINE = "Autonomous Leak Sentinel & Forensic Intelligence System"
ADMIN_PASSWORD = "ROYAL2026"

st.set_page_config(page_title=f"{BRAND_NAME} | Private Security", page_icon="⚜️", layout="wide")

st.markdown("""
    <style>
    .stApp { background: radial-gradient(circle at top, #1A1F2C 0%, #07090E 100%); }
    .stButton>button {
        background: linear-gradient(135deg, #D4AF37 0%, #AA8220 100%);
        color: #07090E; font-weight: 800; letter-spacing: 1px;
        border-radius: 8px; border: 1px solid #F3E5AB; padding: 0.6rem 2rem; width: 100%;
    }
    .vault-card {
        background: rgba(21, 25, 34, 0.75); border: 1px solid rgba(212, 175, 55, 0.4);
        border-radius: 16px; padding: 35px; text-align: center; margin-bottom: 20px;
    }
    .gold-title { color: #D4AF37; font-size: 2.4rem; font-weight: 800; letter-spacing: 3px; }
    .sub-badge { color: #94A3B8; font-size: 0.85rem; letter-spacing: 2px; }
    </style>
""", unsafe_allow_html=True)

def init_db():
    conn = sqlite3.connect("aurelius_vault.db")
    conn.execute('''CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT, asset_type TEXT, asset_name TEXT,
                    recipient TEXT, trace_id TEXT, status TEXT)''')
    conn.commit()
    conn.close()

init_db()

def log_activity(asset_type, asset_name, recipient, trace_id, status="🔒 PROTECTED"):
    conn = sqlite3.connect("aurelius_vault.db")
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("INSERT INTO audit_logs (timestamp, asset_type, asset_name, recipient, trace_id, status) VALUES (?, ?, ?, ?, ?, ?)",
                 (ts, asset_type, asset_name, recipient, trace_id, status))
    conn.commit()
    conn.close()

def get_all_logs():
    conn = sqlite3.connect("aurelius_vault.db")
    df = pd.read_sql_query("SELECT timestamp AS 'Timestamp', asset_type AS 'Asset Type', asset_name AS 'File / Briefing', recipient AS 'Recipient', trace_id AS 'Forensic Trace ID', status AS 'Status' FROM audit_logs ORDER BY id DESC", conn)
    conn.close()
    return df

def generate_trace_id(identifier):
    clean_id = identifier.split("@")[0].replace(".", "_")
    short_hash = hashlib.sha256(f"{identifier}{datetime.now()}".encode()).hexdigest()[:6].upper()
    return f"AUR-{short_hash}-{clean_id}"
def send_secure_email(sender_email, app_password, recipient_email, subject, body, file_bytes=None, filename=None):
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, sender_email, recipient_email
    msg.set_content(body)
    if file_bytes and filename:
        msg.add_attachment(file_bytes, maintype="application", subtype="octet-stream", filename=filename)
    with smtplib.SMTP_SSL("https://gmail.com", 465) as smtp:
        smtp.login(sender_email, app_password)
        smtp.send_message(msg)

def scan_web_for_leaks(query_phrase):
    try:
        url = "https://duckduckgo.com" + urllib.parse.quote(query_phrase)
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        html = urllib.request.urlopen(req, timeout=8).read().decode('utf-8', errors='ignore')
        snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', html, re.S)
        urls = re.findall(r'class="result__url"[^>]*>(.*?)</a>', html, re.S)
        return [(re.sub(r'<.*?>', '', u).strip(), re.sub(r'<.*?>', '', s).strip()) for s, u in zip(snippets[:3], urls[:3])]
    except Exception:
        return []

if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

if not st.session_state["authenticated"]:
    col1, col2, col3 = st.columns([1, 1.4, 1])
    with col2:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown(f'<div class="vault-card"><div style="font-size:3rem;">⚜️</div><div class="gold-title">{BRAND_NAME}</div><div class="sub-badge">AUTONOMOUS LEAK SENTINEL</div></div>', unsafe_allow_html=True)
        pwd = st.text_input("ENTER MASTER CIPHER KEY", type="password", placeholder="Type ROYAL2026 here...")
        if st.button("AUTHENTICATE & UNLOCK"):
            if pwd.strip() == ADMIN_PASSWORD:
                st.session_state["authenticated"] = True
                st.rerun()
            else:
                st.error("❌ ACCESS DENIED — INVALID CIPHER KEY")
    st.stop()

ZERO, ONE, SEP = '\u200b', '\u200c', '\u200d'

def hide_text(msg, trace_id):
    binary = ''.join(format(ord(c), '08b') for c in trace_id)
    inv = SEP + ''.join(ZERO if b == '0' else ONE for b in binary) + SEP
    return msg.replace(" ", " " + inv, 1) if " " in msg else msg + inv

def detect_text(leaked_msg):
    match = re.search(f"{SEP}([{ZERO}{ONE}]+){SEP}", leaked_msg)
    if not match: return None
    binary = ''.join('0' if c == ZERO else '1' for c in match.group(1))
    return ''.join(chr(int(binary[i:i+8], 2)) for i in range(0, len(binary), 8))

def create_watermark_overlay(trace_id, width, height):
    packet = io.BytesIO()
    can = canvas.Canvas(packet, pagesize=(width, height))
    can.setFillColorRGB(0.5, 0.5, 0.5, alpha=0.015)
    can.setFont("Helvetica", 10)
    can.saveState()
    can.translate(width / 2, height / 2)
    can.rotate(35)
    for y in range(-int(height), int(height), 120):
        for x in range(-int(width), int(width), 250):
            can.drawString(x, y, f"CONFIDENTIAL • {trace_id}")
    can.restoreState()
    can.save()
    packet.seek(0)
    return PdfReader(packet).pages[0]

def protect_pdf_bytes(pdf_bytes, trace_id):
    reader = PdfReader(io.BytesIO(pdf_bytes))
    writer = PdfWriter()
    for page in reader.pages:
        wm_page = create_watermark_overlay(trace_id, float(page.mediabox.width), float(page.mediabox.height))
        page.merge_page(wm_page)
        writer.add_page(page)
    writer.add_metadata({"/Author": "Aurelius_Vault", "/Forensic_Trace_ID": trace_id})
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()

def detect_pdf_bytes(pdf_bytes):
    reader = PdfReader(io.BytesIO(pdf_bytes))
    meta = reader.metadata
    if meta and "/Forensic_Trace_ID" in meta: return meta["/Forensic_Trace_ID"]
    for page in reader.pages:
        match = re.search(r"AUR-[A-Z0-9]{6}-[A-Za-z0-9_]+", page.extract_text() or "")
        if match: return match.group(0)
    return None

def protect_img_bytes(img_bytes, trace_id):
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    pixels = img.load()
    binary_data = ''.join(format(ord(c), '08b') for c in (trace_id + "###"))
    idx, w, h = 0, img.size[0], img.size[1]
    for y in range(h):
        for x in range(w):
            if idx < len(binary_data):
                r, g, b = pixels[x, y]
                pixels[x, y] = ((r & ~1) | int(binary_data[idx]), g, b)
                idx += 1
            else: break
        if idx >= len(binary_data): break
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()

def detect_img_bytes(img_bytes):
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    pixels = img.load()
    w, h = img.size
    binary_data = "".join(str(pixels[x, y][0] & 1) for y in range(h) for x in range(w))
    decoded = ""
    for i in range(0, len(binary_data), 8):
        byte = binary_data[i:i+8]
        if len(byte) < 8: break
        decoded += chr(int(byte, 2))
        if decoded.endswith("###"): return decoded[:-3]
    return None
top_col1, top_col2 = st.columns([4, 1])
with top_col1:
    st.markdown(f"<h1 style='color:#D4AF37; letter-spacing:2px;'>⚜️ {BRAND_NAME}</h1>", unsafe_allow_html=True)
    st.markdown(f"*{TAGLINE}*")
with top_col2:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔒 LOCK VAULT"):
        st.session_state["authenticated"] = False
        st.rerun()

st.divider()
tab1, tab2, tab3 = st.tabs(["🚀 1. 1-CLICK PROTECT & SEND", "🛰️ 2. AUTO WEB SENTINEL & TRACE", "📜 3. PERMANENT AUDIT LOG"])

with tab1:
    file_type = st.selectbox("Select Asset Classification:", ["PDF Document (Dual-Layer Screenshot Proof)", "Image / Poster (Steganography)", "Secret Text / Briefing"])
    delivery_mode = st.radio("Delivery Mode:", ["📦 Download Protected Batch (ZIP / Copy)", "⚡ 1-Click Auto-Email to Recipients"], horizontal=True)
    if delivery_mode == "⚡ 1-Click Auto-Email to Recipients":
        c1, c2 = st.columns(2)
        sender_email = c1.text_input("Your Gmail Address:", placeholder="executive@gmail.com")
        app_pass = c2.text_input("Gmail App Password:", type="password")
        recipients_input = st.text_input("Recipient Emails (comma-separated):", "vikram@example.com, ananya@example.com")
        email_subject = st.text_input("Email Subject:", "Confidential: Classified Project Brief")
    else:
        recipients_input = st.text_input("Recipient Names (comma-separated):", "Director_Vikram, Actress_Ananya, Manager_Rahul")
    recipients = [r.strip() for r in recipients_input.split(",") if r.strip()]

    if file_type == "Secret Text / Briefing":
        secret_msg = st.text_area("Enter Classified Briefing:")
        if st.button("🚀 EXECUTE 1-CLICK PROTECTION") and secret_msg:
            for r in recipients:
                tid = generate_trace_id(r)
                ptxt = hide_text(secret_msg, tid)
                if delivery_mode == "⚡ 1-Click Auto-Email to Recipients":
                    try:
                        send_secure_email(sender_email, app_pass, r, email_subject, ptxt)
                        log_activity("Auto-Email Text", secret_msg[:20] + "...", r, tid, "📧 SENT")
                        st.success(f"📧 Sent to **{r}**")
                    except Exception as e: st.error(f"Failed: {e}")
                else:
                    log_activity("Text Briefing", secret_msg[:20] + "...", r, tid)
                    st.code(ptxt, language="text")
                    st.caption(f"👆 Trace ID: **`{tid}`** ({r})")

    elif file_type == "PDF Document (Dual-Layer Screenshot Proof)":
        up_pdf = st.file_uploader("Upload Master PDF", type=["pdf"])
        if up_pdf and st.button("🚀 EXECUTE 1-CLICK PDF PROTECTION"):
            zbuf = io.BytesIO()
            with zipfile.ZipFile(zbuf, "w") as zf:
                for r in recipients:
                    tid = generate_trace_id(r)
                    pdata = protect_pdf_bytes(up_pdf.read(), tid)
                    up_pdf.seek(0)
                    if delivery_mode == "⚡ 1-Click Auto-Email to Recipients":
                        try:
                            send_secure_email(sender_email, app_pass, r, email_subject, "Confidential document attached.", pdata, up_pdf.name)
                            log_activity("Auto-Email PDF", up_pdf.name, r, tid, "📧 SENT")
                            st.success(f"📧 Sent PDF to **{r}**")
                        except Exception as e: st.error(f"Failed: {e}")
                    else:
                        zf.writestr(f"{tid}_{up_pdf.name}", pdata)
                        log_activity("Dual-Layer PDF", up_pdf.name, r, tid)
            if delivery_mode != "⚡ 1-Click Auto-Email to Recipients":
                st.success("✅ Dual-Layer PDFs generated!")
                st.download_button("⬇️ DOWNLOAD ZIP", zbuf.getvalue(), "Aurelius_PDFs.zip", "application/zip")

    elif file_type == "Image / Poster (Steganography)":
        up_img = st.file_uploader("Upload Master Image", type=["png", "jpg", "jpeg"])
        if up_img and st.button("🚀 EXECUTE 1-CLICK IMAGE PROTECTION"):
            zbuf = io.BytesIO()
            with zipfile.ZipFile(zbuf, "w") as zf:
                for r in recipients:
                    tid = generate_trace_id(r)
                    idata = protect_img_bytes(up_img.read(), tid)
                    up_img.seek(0)
                    if delivery_mode == "⚡ 1-Click Auto-Email to Recipients":
                        try:
                            send_secure_email(sender_email, app_pass, r, email_subject, "Confidential visual attached.", idata, "Confidential.png")
                            log_activity("Auto-Email Image", up_img.name, r, tid, "📧 SENT")
                            st.success(f"📧 Sent Image to **{r}**")
                        except Exception as e: st.error(f"Failed: {e}")
                    else:
                        zf.writestr(f"{tid}.png", idata)
                        log_activity("Stego Image", up_img.name, r, tid)
            if delivery_mode != "⚡ 1-Click Auto-Email to Recipients":
                st.success("✅ Pixel-Tracked Images generated!")
                st.download_button("⬇️ DOWNLOAD ZIP", zbuf.getvalue(), "Aurelius_Images.zip", "application/zip")

with tab2:
    st.subheader("🛰️ Autonomous Web Crawler & Instant Breach Detector")
    col_w1, col_w2 = st.columns([3, 1])
    secret_phrase = col_w1.text_input("Enter Secret Project Phrase / Script Line:", placeholder="e.g., Project Alpha Mumbai shoot")
    if col_w1.button("📡 AUTO-SCAN INTERNET & IDENTIFY LEAKER") and secret_phrase:
        with st.spinner("Scanning surface web & forums for unauthorized leaks..."):
            hits = scan_web_for_leaks(secret_phrase)
            if hits:
                st.error(f"🚨 CRITICAL ALERT: Leak detected across {len(hits)} web source(s)!")
                for url, snippet in hits:
                    st.markdown(f"**Leaked Source:** `{url}`")
                    st.info(f"Snippet: {snippet}")
                    culprit = detect_text(snippet)
                    if culprit: st.error(f"🎯 CULPRIT IDENTIFIED: **`{culprit}`**")
            else:
                st.success("✅ Scan Complete: No public leaks found on the open web.")
                
    if col_w2.button("⚡ SIMULATE LIVE LEAK"):
        logs_df = get_all_logs()
        if not logs_df.empty:
            sample = logs_df.iloc[0]
            tid_leaked = sample['Forensic Trace ID']
            conn = sqlite3.connect("aurelius_vault.db")
            conn.execute("UPDATE audit_logs SET status = '🚨 LEAKED' WHERE trace_id = ?", (tid_leaked,))
            conn.commit()
            conn.close()
            st.error(f"🚨 AUTO-SENTINEL ALERT: Secret asset **'{sample['File / Briefing']}'** detected on a public forum!")
            st.warning(f"🎯 AUTOMATICALLY TRACED TO: **`{tid_leaked}`** ({sample['Recipient']}) — Database Status Updated!")
        else:
           st.info("Distribute 1 asset in Tab 1 first to simulate!")
           
    st.divider()
    scan_type = st.radio("Manual File Scan:", ["Leaked PDF", "Leaked Image", "Leaked Text"], horizontal=True)
    if scan_type == "Leaked Text":
        ltxt = st.text_area("Paste Leaked Text:")
        if st.button("🚨 FIND LEAKER"):
            c = detect_text(ltxt)
            if c: st.error(f"🚨 BREACH IDENTIFIED! Trace ID: **`{c}`**")
            else: st.warning("No signature found.")
    elif scan_type == "Leaked PDF":
        lpdf = st.file_uploader("Upload Leaked PDF", type=["pdf"], key="scan_pdf")
        if lpdf and st.button("🚨 FIND LEAKER"):
            c = detect_pdf_bytes(lpdf.read())
            if c: st.error(f"🚨 BREACH IDENTIFIED! Trace ID: **`{c}`**")
            else: st.warning("No signature found.")
    elif scan_type == "Leaked Image":
        limg = st.file_uploader("Upload Leaked Image", type=["png", "jpg", "jpeg"], key="scan_img")
        if limg and st.button("🚨 FIND LEAKER"):
            c = detect_img_bytes(limg.read())
            if c: st.error(f"🚨 BREACH IDENTIFIED! Trace ID: **`{c}`**")
            else: st.warning("No signature found.")

with tab3:
    st.subheader("📜 Permanent Executive Chain-of-Custody Database")
    logs_df = get_all_logs()
    if not logs_df.empty:
        st.dataframe(logs_df, use_container_width=True)
        b1, b2 = st.columns(2)
        b1.download_button("⬇️ EXPORT EVIDENCE REPORT (CSV)", logs_df.to_csv(index=False).encode("utf-8"), "Aurelius_Audit_Report.csv", "text/csv")
        if b2.button("🗑️ CLEAR ALL LOGS"):
            conn = sqlite3.connect("aurelius_vault.db")
            conn.execute("DELETE FROM audit_logs")
            conn.commit()
            conn.close()
            st.rerun()
    else:
        st.info("Database is ready. Execute a 1-Click protection in Tab 1 to record your first entry.")
