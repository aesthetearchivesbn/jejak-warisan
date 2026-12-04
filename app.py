"""Streamlit interface for Jejak Warisan. Blockchain logic lives in registry.py.

Design: deep teal and Brunei gold on cream, serif headings, sans-serif body text,
and a songket-inspired band under every page title. Theme colours are in
.streamlit/config.toml; fonts and decoration are added with the CSS below.
"""
import html
import math
import os
import re

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from registry import (ACCESS_RULES, ACCESS_TIERS, COMMIT_TYPES, CONSENT_TYPES, ICH_ELEMENTS,
                      MEDIA_TYPES, ROLES, Registry, fingerprint, public_id, verify_signature)

CREDIT = "Developed by Aesthete Archives with the aid of Claude"
SIM_LABEL = "Blockchain simulation: not a real blockchain network"
# Plain-English display names. Stored values in registry.py are unchanged.
DISPLAY = {"Adat Perkahwinan": "Wedding customs"}
# Dropdown order on Register media: Wedding customs sits under Traditional Music.
ICH_FORM_ORDER = [e for e in ICH_ELEMENTS if e not in ("Adat Perkahwinan", "Other")] + ["Adat Perkahwinan", "Other"]

ICON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icon.png")
st.set_page_config(page_title="Jejak Warisan",
                   page_icon=ICON_PATH if os.path.exists(ICON_PATH) else "◆",
                   layout="centered")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Inter:wght@400;500;600&display=swap');
:root {
  --teal:#0F4C4A; --teal2:#1B6B66; --gold:#C9A227; --gold2:#E8C766; --cream:#FBF6EC;
  --paper:#FFFDF7; --ink:#1F2A2A; --muted:#5E6B68; --ok:#1E7B4F; --okbg:#E3F3EA;
  --bad:#B3261E; --badbg:#FBE7E5; --maroon:#7A1F2B;
}
html, body, .stApp, .stMarkdown, p, li, label, input, textarea, button, select {
  font-family:'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
h1, h2, h3, h4, .jw-serif { font-family:'Cormorant Garamond', Georgia, 'Times New Roman', serif !important;
  color:var(--teal) !important; letter-spacing:.2px; }
h2 { font-size:1.75rem !important; } h3 { font-size:1.4rem !important; }
.block-container { max-width:1000px; padding-top:4.5rem; padding-bottom:3rem; }

/* Page header with songket band */
.jw-kicker { font:600 .72rem/1 'Inter',sans-serif; letter-spacing:.28em; color:var(--gold); text-transform:uppercase; }
.jw-title { font-family:'Cormorant Garamond', Georgia, serif; font-weight:700; font-size:2.7rem;
  line-height:1.1; color:var(--teal); margin:.35rem 0 .2rem; }
.jw-sub { color:var(--muted); font-size:1rem; margin-bottom:.6rem; }
.songket { height:16px; margin:.5rem 0 .9rem; border-top:3px solid var(--gold); border-bottom:3px solid var(--gold);
  background:
    repeating-linear-gradient(45deg, var(--gold) 0 5px, transparent 5px 12px),
    repeating-linear-gradient(-45deg, var(--gold2) 0 5px, transparent 5px 12px),
    linear-gradient(var(--teal), var(--teal)); }
.songket.thin { height:8px; border-width:2px; }
.sim { display:inline-block; background:#FFF4D6; border:1px solid var(--gold); color:#6B4E00;
  font-size:.8rem; font-weight:600; padding:.3rem .7rem; border-radius:999px; margin-bottom:1rem; }

/* Pills and status */
.pill { display:inline-block; padding:.18rem .65rem; border-radius:999px; font-weight:600; font-size:.8rem; }
.pill.ok { background:var(--okbg); color:var(--ok); border:1px solid #9FD3B6; }
.pill.bad { background:var(--badbg); color:var(--bad); border:1px solid #EBA8A2; }
.pill.neutral { background:#EEF3F2; color:var(--teal); border:1px solid #C5D6D3; }

/* Sidebar */
section[data-testid="stSidebar"] { border-right:3px solid var(--gold); }
.side-brand { background:var(--teal); border-radius:14px; padding:1rem 1rem .8rem; margin-bottom:.8rem;
  box-shadow:0 2px 8px rgba(15,76,74,.25); }
.side-brand .name { font-family:'Cormorant Garamond', Georgia, serif; font-size:1.9rem; font-weight:700; color:var(--gold2); line-height:1; }
.side-brand .tag { color:#E8F0EE; font-size:.78rem; margin-top:.3rem; }.side-status { background:var(--paper); border:1px solid #E5D9BE; border-radius:12px; padding:.7rem .8rem; margin:.4rem 0 .8rem; }
.side-status .row { display:flex; justify-content:space-between; align-items:center; font-size:.86rem; padding:.18rem 0; }
.side-status .num { font-weight:600; color:var(--teal); }

/* Cards */
.card { background:var(--paper); border:1px solid #E8DEC6; border-radius:14px; padding:1rem 1.1rem;
  box-shadow:0 1px 3px rgba(0,0,0,.04); margin-bottom:.8rem; }
.hero { background:linear-gradient(135deg, var(--teal) 0%, var(--teal2) 100%); color:#F4EEDD; border-radius:18px;
  padding:1.5rem 1.6rem; margin-bottom:1rem; border-bottom:5px solid var(--gold); }
.hero .big { font-family:'Cormorant Garamond', Georgia, serif; font-size:2.6rem; font-weight:700; color:var(--gold2); line-height:1.05; }
.hero .tagline { font-family:'Cormorant Garamond', Georgia, serif; font-style:italic; font-size:1.35rem;
  color:#F7EBC6; margin-top:.25rem; letter-spacing:.3px; }
.hero .rule { width:64px; height:2px; background:var(--gold); margin:.9rem 0 .8rem; }
.hero .meaning { color:#FBEFC4; font-size:.95rem; margin:0; }
.hero .meaning i { color:#FFFFFF; font-style:italic; }
.hero p { color:#E9F1EF; margin:.5rem 0 0; }
.steps { display:grid; grid-template-columns:repeat(4, 1fr); gap:.7rem; margin:.4rem 0 1rem; }
.step { background:var(--paper); border:1px solid #E8DEC6; border-top:4px solid var(--gold); border-radius:12px; padding:.8rem; }
.step .n { font-family:'Cormorant Garamond', Georgia, serif; font-size:1.6rem; font-weight:700; color:var(--gold); line-height:1; }
.step .t { font-weight:600; color:var(--teal); margin:.2rem 0; }
.step .d { font-size:.84rem; color:var(--muted); }

/* Chain of block cards */
.chain { display:flex; flex-wrap:wrap; align-items:stretch; gap:.4rem; margin:.4rem 0 1rem; }
.blk { flex:0 0 150px; background:var(--paper); border:2px solid var(--teal); border-radius:12px; padding:.6rem .7rem;
  font-size:.78rem; box-shadow:0 2px 6px rgba(15,76,74,.12); }
.blk .bh { font-family:'Cormorant Garamond', Georgia, serif; font-size:1.25rem; font-weight:700; color:var(--teal); }
.blk .meta { color:var(--muted); margin:.1rem 0 .3rem; }
.blk code { font-size:.7rem; background:#F2E8D3; color:var(--ink); padding:.05rem .25rem; border-radius:4px; }
.blk .st { margin-top:.4rem; }
.blk.bad { border-color:var(--bad); background:var(--badbg); }
.blk.bad .bh { color:var(--bad); }
.blk.sel { outline:3px solid var(--gold); outline-offset:2px; }
.link { align-self:center; font-size:1.3rem; color:var(--gold); font-weight:700; }
.link.bad { color:var(--bad); }

/* Provenance timeline */
.tl { border-left:3px solid var(--gold); margin:.5rem 0 1rem .5rem; padding-left:1.1rem; }
.tl-item { position:relative; background:var(--paper); border:1px solid #E8DEC6; border-radius:12px; padding:.7rem .9rem; margin-bottom:.7rem; }
.tl-item::before { content:""; position:absolute; left:-1.62rem; top:1rem; width:14px; height:14px; border-radius:50%;
  background:var(--teal); border:3px solid var(--cream); box-shadow:0 0 0 2px var(--gold); }
.tl-item.k-COMMIT::before { background:var(--maroon); } .tl-item.k-UPDATE::before { background:var(--gold); }
.tl-item.k-ACCESS::before { background:#8A9997; } .tl-item.pending { border-style:dashed; }
.tl-meta { font-size:.75rem; color:var(--muted); } .tl-title { font-weight:600; color:var(--teal); margin:.15rem 0; }
.tl-body { font-size:.9rem; } .tl-sig { font-size:.78rem; margin-top:.35rem; }
.tl-sig.ok { color:var(--ok); } .tl-sig.bad { color:var(--bad); font-weight:600; } .tl-sig.neutral { color:var(--muted); }

/* Metrics, buttons, footer */
div[data-testid="stMetric"] { background:var(--paper); border:1px solid #E8DEC6; border-left:5px solid var(--gold);
  border-radius:12px; padding:.6rem .9rem; }
div[data-testid="stMetricValue"] { color:var(--teal); font-family:'Cormorant Garamond', Georgia, serif; }
.stButton button, .stDownloadButton button, .stFormSubmitButton button { border-radius:10px; font-weight:600; }
.jw-footer { margin-top:2.5rem; text-align:center; color:var(--muted); font-size:.85rem; }
.jw-footer b { color:var(--teal); }

/* Smartphones */
@media (max-width: 640px) {
  .block-container { padding:3.6rem .9rem 2.5rem; }
  .jw-title { font-size:2rem; }
  .hero { padding:1.1rem; } .hero .big { font-size:2rem; } .hero .tagline { font-size:1.15rem; }
  .steps { grid-template-columns:1fr 1fr; }
  .chain { flex-direction:column; }
  .blk { flex:1 1 auto; width:100%; }
  .link { transform:rotate(90deg); align-self:center; margin:-.2rem 0; }
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

esc = html.escape


def disp(value):
    """Plain-English display name for a stored value."""
    return DISPLAY.get(value, value)


# --- App state (memory only) ---
if "registry" not in st.session_state:
    reg = Registry()
    st.session_state.demo_keys = reg.seed_samples()
    st.session_state.registry = reg
registry = st.session_state.registry

PAGES = ["Home", "Register media", "Mine block", "Registry explorer", "Provenance & certificate",
         "Verify media", "Access & consent", "Tamper demo", "Dashboard"]


def first_broken(problems):
    """Index of the first block named in validation problems, or None."""
    idx = [int(m.group(1)) for p in problems if (m := re.match(r"Block (\d+):", p))]
    if any(p.startswith("Genesis") for p in problems):
        idx.append(0)
    return min(idx) if idx else None


chain_valid, chain_problems = registry.validate()
broken_from = first_broken(chain_problems)

# --- Sidebar ---
st.sidebar.markdown(
    f"""<div class="side-brand"><div class="name">Jejak Warisan</div>
    <div class="tag">Provenance &amp; Consent Registry for Brunei ICH Media</div></div>""",
    unsafe_allow_html=True,
)
# The practitioner key is entered on the Access & consent page and kept for the whole session.
if "practitioner_key" not in st.session_state:
    st.session_state.practitioner_key = ""
key = st.session_state.practitioner_key
page = st.sidebar.radio("Go to", PAGES)
status_pill = '<span class="pill ok">VALID</span>' if chain_valid else '<span class="pill bad">BROKEN</span>'
st.sidebar.markdown(
    f"""<div class="side-status">
    <div class="row"><span>Chain status</span>{status_pill}</div>
    <div class="row"><span>Blocks</span><span class="num">{len(registry.chain)}</span></div>
    <div class="row"><span>Pending transactions</span><span class="num">{len(registry.pending)}</span></div>
    <div class="row"><span>Difficulty</span><span class="num">{registry.difficulty} zeros</span></div>
    <div class="row"><span>Practitioner key</span><span class="num">{"Entered" if key else "None"}</span></div>
    </div>""",
    unsafe_allow_html=True,
)
role = st.sidebar.selectbox("Simulated role", ROLES)
st.sidebar.warning(SIM_LABEL)
if registry.is_tampered:
    st.sidebar.error("Chain has been tampered with. Restore it on the Tamper demo page.")


# --- Shared display helpers ---

def header(title, subtitle=""):
    sub = f'<div class="jw-sub">{esc(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f"""<div class="jw-kicker">Jejak Warisan</div>
        <div class="jw-title">{esc(title)}</div>{sub}
        <div class="songket"></div>
        <span class="sim">{esc(SIM_LABEL)}</span>""",
        unsafe_allow_html=True,
    )


def footer():
    st.markdown(
        f"""<div class="jw-footer"><div class="songket thin"></div>
        Jejak Warisan · {esc(CREDIT)}<br>
        {esc(SIM_LABEL)}</div>""",
        unsafe_allow_html=True,
    )


def pill(ok, yes="VALID", no="BROKEN"):
    return f'<span class="pill {"ok" if ok else "bad"}">{yes if ok else no}</span>'


def chain_html(selected=None):
    """Linked block cards. Cards turn red from the first broken block onward."""
    parts = []
    for i, block in enumerate(registry.chain):
        bad = broken_from is not None and i >= broken_from
        cls = "blk" + (" bad" if bad else "") + (" sel" if selected == i else "")
        if bad:
            state = '<span class="pill bad">BROKEN</span>' if i == broken_from else '<span class="pill bad">Untrusted</span>'
        else:
            state = '<span class="pill ok">VALID</span>'
        types = sorted({str(tx.get("type", "NOTE")) for tx in block.transactions})
        parts.append(
            f'<div class="{cls}"><div class="bh">Block {i}</div>'
            f'<div class="meta">{len(block.transactions)} transaction(s)<br>{esc(", ".join(types))}</div>'
            f'Hash <code>{esc(block.hash[:10])}…</code><br>'
            f'Prev <code>{esc(block.previous_hash[:10])}…</code><br>'
            f'Nonce {block.nonce:,}<div class="st">{state}</div></div>'
        )
        if i < len(registry.chain) - 1:
            next_bad = broken_from is not None and i + 1 >= broken_from
            parts.append(f'<div class="link{" bad" if next_bad else ""}">➜</div>')
    return '<div class="chain">' + "".join(parts) + "</div>"


def show_validation(valid, problems):
    if valid:
        st.success("VALID: every hash, link, proof-of-work, Merkle root and signature check passes.")
    else:
        st.error("BROKEN: " + " ".join(problems[:1]) + (f" (+{len(problems) - 1} more)" if len(problems) > 1 else ""))
        for p in problems:
            st.write(f"- {p}")


def sig_line(tx):
    if "signature" not in tx:
        return ""
    return (f"  \n  Signer: `{tx.get('signer', '?')}` · Signature (simulated HMAC): "
            f"`{str(tx['signature'])[:16]}...`")


def show_tx(tx):
    kind = tx.get("type")
    if kind == "REGISTER":
        who = tx.get("practitioner", "Anonymous (name not recorded)")
        st.markdown(
            f"- **REGISTER** · {tx['title']}  \n"
            f"  {disp(tx['ich_element'])} · {tx['community']} · Practitioner: {who}  \n"
            f"  Media: {tx['media_type']} · Consent: {tx['consent']} · "
            f"Access: {tx['access_tier']} · Licence: {tx['licence'] or '-'}  \n"
            f"  Content ID: `{tx.get('content_id', '-')}`  \n"
            f"  Fingerprint: `{tx['fingerprint']}`"
            f"{sig_line(tx)}  \n"
            f"  _{tx['timestamp']}_"
        )
    elif kind == "ACCESS":
        key_note = " · practitioner key verified" if tx.get("practitioner_key_verified") else ""
        colour = "green" if tx.get("decision") == "GRANTED" else "red"
        st.markdown(
            f"- **ACCESS** · :{colour}[**{tx['decision']}**] for {tx['role']}{key_note}  \n"
            f"  {tx['reason']}  \n"
            f"  Record: `{str(tx['fingerprint'])[:16]}...` · _{tx['timestamp']}_"
        )
    elif kind == "UPDATE":
        st.markdown(
            f"- **UPDATE** by {tx['role']} · {tx['change']}  \n"
            f"  Record: `{str(tx['fingerprint'])[:16]}...` · _{tx['timestamp']}_"
            f"{sig_line(tx)}"
        )
    elif kind == "COMMIT":
        to = f" · Counterparty: {tx['counterparty']}" if tx.get("counterparty") else ""
        st.markdown(
            f"- **COMMIT** · {tx['event_type']}{to}  \n"
            f"  {tx['description']}  \n"
            f"  Record: `{str(tx['fingerprint'])[:16]}...` · _{tx['timestamp']}_"
            f"{sig_line(tx)}"
        )
    else:
        st.write(f"- {tx['data']}  \n  _{tx['timestamp']}_")


def show_block(block):
    with st.container(border=True):
        st.markdown(f"#### Block {block.index}")
        st.write(f"**Timestamp:** {block.timestamp}")
        st.write(f"**Nonce:** {block.nonce}")
        st.write("**Transactions:**")
        for tx in block.transactions:
            show_tx(tx)
        st.write("**Merkle root:**")
        st.code(block.merkle_root, language=None)
        st.write("**Previous hash:**")
        st.code(block.previous_hash, language=None)
        st.write("**Hash:**")
        st.code(block.hash, language=None)


def record_card(state):
    who = state.get("practitioner", "Anonymous (name not recorded)")
    status = pill(not state["revoked"], "Consent active", "Consent revoked")
    st.markdown(
        f"""<div class="card"><div class="jw-serif" style="font-size:1.45rem;font-weight:700;color:var(--teal)">
        {esc(state['title'])}</div>
        <div style="color:var(--muted);margin:.2rem 0 .5rem">{esc(disp(state['ich_element']))} · {esc(state['community'])}
        · Practitioner: {esc(who)}</div>
        <span class="pill neutral">{esc(state['access_tier'])}</span>
        <span class="pill neutral">{esc(state['consent'])} consent</span> {status}
        <div style="font-size:.82rem;margin-top:.6rem;word-break:break-all">Content ID
        <code>{esc(state['content_id'])}</code><br>Registered in block {state['registered_in_block']}</div></div>""",
        unsafe_allow_html=True,
    )


def pick_record(label="Record"):
    """Select box over mined records. Stops the page if there are none."""
    states = registry.replay()
    if not states:
        st.info("No mined records yet. Register media and mine a block first.")
        footer()
        st.stop()
    fp = st.selectbox(label, list(states), format_func=lambda f: f"{states[f]['title']} ({f[:10]}...)")
    return fp, states[fp]


def tx_summary(tx):
    kind = tx.get("type", "NOTE")
    if kind == "REGISTER":
        return "Registered", f"{tx.get('title')} · {disp(tx.get('ich_element'))} · {tx.get('community')}"
    if kind == "ACCESS":
        return f"Access request: {tx.get('decision')}", f"{tx.get('role')}. {tx.get('reason')}"
    if kind == "UPDATE":
        return "Access or consent updated", str(tx.get("change"))
    if kind == "COMMIT":
        extra = f" (counterparty: {tx['counterparty']})" if tx.get("counterparty") else ""
        return f"Commit: {tx.get('event_type')}", f"{tx.get('description')}{extra}"
    return "Note", str(tx.get("data", ""))


def certificate_frame_html(cert):
    """Framed paper certificate with a seal, built from registry.certificate() data."""
    e = {k: esc(str(v)) for k, v in cert.items()}
    sig_ok = cert["signature_status"].startswith("Verified")
    sig_bad = cert["signature_status"].startswith("NOT")
    chain_ok = cert["chain_status"].startswith("VALID")
    sig_cls = "ok" if sig_ok else ("bad" if sig_bad else "neutral")
    seal_a, seal_b, seal_ink = ("#F3D77A", "#B8871B", "#5A4108") if chain_ok else ("#F2A39C", "#A3261E", "#4A0F0B")
    seal_text = "JEJAK WARISAN · SIMULATED SEAL · " if chain_ok else "CHAIN BROKEN · DO NOT TRUST · "
    rows = [
        ("Practitioner", e["practitioner"]), ("Community", e["community"]),
        ("Heritage element", esc(disp(cert["ich_element"]))), ("Media type", e["media_type"]),
        ("Licence", e["licence"]), ("Consent", e["consent"]), ("Access tier", e["access_tier"]),
        ("Content ID", f"<code>{e['content_id']}</code>"),
        ("SHA-256 fingerprint", f"<code>{e['fingerprint']}</code>"),
        ("Block", f"#{e['block_index']} · <code>{e['block_hash']}</code>"),
        ("Merkle root", f"<code>{e['merkle_root']}</code>"),
        ("Practitioner public ID", f"<code>{e['practitioner_id']}</code>"),
        ("Registered", e["registered_at"]),
        ("Signature", f"<code>{e['signature']}</code>"),
        ("Signature status", f'<span class="st {sig_cls}">{e["signature_status"]}</span>'),
        ("Chain status", f'<span class="st {"ok" if chain_ok else "bad"}">{e["chain_status"]}</span>'),
        ("Provenance events", e["events"]),
    ]
    body = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows)
    scallops = "".join(
        f'<circle cx="{60 + 54 * math.cos(i * math.pi / 12):.1f}" '
        f'cy="{60 + 54 * math.sin(i * math.pi / 12):.1f}" r="6"/>' for i in range(24)
    )
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Certificate of authenticity: {e['title']}</title>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
 body {{ margin:0; padding:18px; background:#FBF6EC; font-family:Inter, system-ui, sans-serif; color:#1F2A2A; }}
 .frame {{ max-width:820px; margin:auto; padding:14px; background:#0F4C4A; border-radius:6px;
   box-shadow:0 10px 30px rgba(15,76,74,.35); }}
 .mat {{ padding:10px; background:#C9A227; }}
 .paper {{ position:relative; background:#FFFDF7; padding:34px 40px 30px; border:2px solid #8A6D1D;
   background-image:radial-gradient(circle at 20% 10%, #FFF8E6 0, transparent 60%), radial-gradient(circle at 90% 90%, #F6EEDA 0, transparent 50%); }}
 .band {{ height:12px; border-top:2px solid #C9A227; border-bottom:2px solid #C9A227;
   background:repeating-linear-gradient(45deg,#C9A227 0 4px,transparent 4px 10px),
   repeating-linear-gradient(-45deg,#E8C766 0 4px,transparent 4px 10px),#0F4C4A; }}
 .sim {{ margin:14px 0 6px; text-align:center; font-size:12px; font-weight:600; color:#6B4E00;
   background:#FFF4D6; border:1px solid #C9A227; border-radius:999px; padding:6px 10px; }}
 .kicker {{ text-align:center; letter-spacing:.3em; font-size:11px; color:#8A6D1D; margin-top:14px; font-weight:600; }}
 h1 {{ font-family:'Cormorant Garamond', Georgia, serif; text-align:center; color:#0F4C4A; font-size:40px; margin:4px 0 0; }}
 .lead {{ text-align:center; color:#5E6B68; margin:6px 0 2px; font-size:14px; }}
 .title {{ font-family:'Cormorant Garamond', Georgia, serif; text-align:center; font-size:30px; font-weight:700;
   color:#7A1F2B; margin:8px 0 18px; }}
 table {{ width:100%; border-collapse:collapse; font-size:13.5px; }}
 th {{ text-align:left; width:32%; padding:7px 8px; color:#0F4C4A; vertical-align:top; font-weight:600; }}
 td {{ padding:7px 8px; word-break:break-all; }}
 tr {{ border-bottom:1px solid #EDE2C8; }}
 code {{ font-size:12px; }}
 .st.ok {{ color:#1E7B4F; font-weight:600; }} .st.bad {{ color:#B3261E; font-weight:600; }} .st.neutral {{ color:#5E6B68; }}
 .seal {{ display:block; width:130px; height:130px; margin:22px auto 6px; filter:drop-shadow(0 3px 4px rgba(0,0,0,.25)); }}
 .foot {{ text-align:center; font-size:11.5px; color:#5E6B68; margin-top:10px; line-height:1.5; }}
 .devs {{ text-align:center; font-size:12px; color:#0F4C4A; margin-top:8px; }}
 @media (max-width:600px) {{ body {{ padding:6px; }} .paper {{ padding:20px 14px; }} h1 {{ font-size:30px; }}
   .title {{ font-size:23px; }} th, td {{ display:block; width:auto; padding:3px 4px; }} th {{ padding-top:9px; }} }}
</style></head><body><div class="frame"><div class="mat"><div class="paper">
<div class="band"></div>
<div class="sim">BLOCKCHAIN SIMULATION: not a real blockchain network. This certificate is a teaching demonstration and has no legal standing.</div>
<div class="kicker">JEJAK WARISAN</div>
<h1>Certificate of Authenticity</h1>
<div class="lead">This certifies that the heritage recording below is registered on the simulated chain</div>
<div class="title">{e['title']}</div>
<table>{body}</table>
<svg class="seal" viewBox="0 0 120 120" role="img" aria-label="Simulated seal">
 <defs><radialGradient id="g" cx="40%" cy="35%"><stop offset="0" stop-color="{seal_a}"/><stop offset="1" stop-color="{seal_b}"/></radialGradient>
 <path id="c" d="M60,60 m-41,0 a41,41 0 1,1 82,0 a41,41 0 1,1 -82,0"/></defs>
 <g fill="url(#g)">{scallops}</g>
 <circle cx="60" cy="60" r="54" fill="url(#g)"/>
 <circle cx="60" cy="60" r="47" fill="none" stroke="{seal_ink}" stroke-width="1.2" stroke-dasharray="2 2.5"/>
 <circle cx="60" cy="60" r="32" fill="none" stroke="{seal_ink}" stroke-width="1"/>
 <text font-size="8.2" font-weight="700" letter-spacing="1.6" fill="{seal_ink}" font-family="Inter, sans-serif"><textPath href="#c">{seal_text}</textPath></text>
 <text x="60" y="70" text-anchor="middle" font-size="30" fill="{seal_ink}">{"✦" if chain_ok else "✕"}</text>
</svg>
<div class="foot">Issued {e['issued_at']}. The media file itself is not stored; only its SHA-256 fingerprint
and the details above are recorded. Signatures are simulated with HMAC-SHA256 and can only be checked
by someone holding the practitioner key.</div>
<div class="devs">Jejak Warisan · {esc(CREDIT)}</div>
<div class="band" style="margin-top:16px"></div>
</div></div></div></body></html>"""


# =========================== Pages ===========================

if page == "Home":
    st.markdown(
        f"""<div class="hero"><div class="big">Jejak Warisan</div>
        <div class="tagline">Every Heritage Leaves A Trace</div>
        <div class="rule"></div>
        <p class="meaning"><i>Jejak</i> means trace or footprint; <i>Warisan</i> means heritage.</p>
        <p>A heritage registry for Brunei's intangible cultural heritage: wedding customs, language,
        recipes, dance and music. Each recording is fingerprinted and recorded on a simulated
        blockchain with the practitioner's consent, so its origin and history can be checked later.</p></div>
        <div class="songket"></div><span class="sim">{esc(SIM_LABEL)}</span>""",
        unsafe_allow_html=True,
    )
    st.markdown(
        """<div class="steps">
        <div class="step"><div class="n">1</div><div class="t">Register</div><div class="d">Fingerprint a recording and add its details with consent.</div></div>
        <div class="step"><div class="n">2</div><div class="t">Mine</div><div class="d">Bundle pending transactions into a proof-of-work block.</div></div>
        <div class="step"><div class="n">3</div><div class="t">Verify</div><div class="d">Check a file against the registry and see its history.</div></div>
        <div class="step"><div class="n">4</div><div class="t">Control</div><div class="d">Practitioners manage access and consent with their key.</div></div>
        </div>""",
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns(3)
    c1.metric("Records", registry.record_counts()["total"])
    c2.metric("Blocks", len(registry.chain))
    c3.metric("Pending", len(registry.pending))

elif page == "Register media":
    header("Register media", "Record a heritage recording with the practitioner's consent")
    st.write(
        "Only the file's SHA-256 fingerprint, a content ID derived from it, and the details below "
        "are recorded. The file itself is never stored."
    )
    st.warning(
        "Chain records cannot be deleted. With **Anonymous** consent the practitioner's "
        "name is checked here but never written to the chain."
    )
    with st.form("register_form", clear_on_submit=True):
        title = st.text_input("Title *")
        ich_element = st.selectbox("Heritage element", ICH_FORM_ORDER, format_func=disp)
        c1, c2 = st.columns(2)
        community = c1.text_input("Community *")
        practitioner = c2.text_input("Practitioner name *")
        c3, c4 = st.columns(2)
        media_type = c3.selectbox("Media type", MEDIA_TYPES)
        consent = c4.selectbox("Consent type", CONSENT_TYPES)
        access_tier = st.selectbox("Access tier", ACCESS_TIERS)
        upload = st.file_uploader("Upload a file")
        pasted = st.text_area("...or paste text")
        existing_key = st.text_input(
            "Existing practitioner key (optional)", type="password",
            help="Leave empty to receive a new secret key for this practitioner.",
        )
        submitted = st.form_submit_button("Register", type="primary", use_container_width=True)

    if submitted:
        content = upload.getvalue() if upload is not None else pasted.encode("utf-8")
        try:
            tx, new_key = registry.register_media(
                content=content, title=title, ich_element=ich_element, community=community,
                practitioner=practitioner, media_type=media_type, consent=consent,
                access_tier=access_tier, licence="", practitioner_key=existing_key,
            )
            st.success("Signed REGISTER transaction added to the pending pool. Mine a block to record it.")
            if new_key:
                st.warning(
                    "**Your secret practitioner key. Copy it now: it is shown only once and is "
                    "never stored.** Only its public ID goes on the chain. You need it to change "
                    "access, revoke consent, record commits and verify signatures."
                )
                st.code(new_key, language=None)
            show_tx(tx)
        except ValueError as e:
            st.error(str(e))
        del content  # the file content is used only for the fingerprint

    st.subheader("Check a fingerprint")
    check = st.file_uploader("Upload a file to see if it is already registered", key="check")
    if check is not None:
        fp = fingerprint(check.getvalue())
        st.code(fp, language=None)
        if registry.is_registered(fp):
            st.success("Already registered.")
        else:
            st.info("Not registered yet.")

elif page == "Mine block":
    header("Mine block", "Bundle pending transactions into a new proof-of-work block")
    st.write(
        f"Bundle all **{len(registry.pending)}** pending transaction(s) into one new block. "
        f"Mining searches for a nonce until the hash starts with {registry.difficulty} zeros."
    )
    for tx in registry.pending:
        show_tx(tx)

    if st.button("Mine block", type="primary", disabled=not registry.pending, use_container_width=True):
        with st.spinner("Mining..."):
            block = registry.mine_pending()
        st.session_state.last_mined = block
        st.rerun()

    if not registry.pending:
        st.info("No pending transactions. Register media or record an access decision, update or commit first.")

    last = st.session_state.get("last_mined")
    if last is not None:
        st.success(f"Block {last.index} mined.")
        col1, col2 = st.columns(2)
        col1.metric("Nonce", f"{last.nonce:,}")
        col2.metric("Mining time", f"{last.mining_time:.3f} s")
        show_block(last)

elif page == "Registry explorer":
    header("Registry explorer", "Every block in the chain, linked by its hashes")
    st.markdown(chain_html(), unsafe_allow_html=True)
    if st.button("Validate chain", type="primary"):
        valid, problems = registry.validate()
        show_validation(valid, problems)

    st.subheader(f"Blocks ({len(registry.chain)})")
    for block in registry.chain:
        bad = broken_from is not None and block.index >= broken_from
        with st.expander(f"{'🔴' if bad else '🟢'} Block {block.index} · {len(block.transactions)} transaction(s)",
                         expanded=block.index == len(registry.chain) - 1):
            show_block(block)

elif page == "Provenance & certificate":
    header("Provenance & certificate", "An asset's full history and its certificate of authenticity")
    fp, state = pick_record("Asset")
    record_card(state)
    key_ok = Registry.key_matches(state, key)
    tab_time, tab_cert, tab_commit = st.tabs(["Timeline", "Certificate", "Record a commit"])

    with tab_time:
        st.caption("Replayed from the chain. Enter the practitioner key on the Access & consent page "
                   "to check signatures.")
        items = []
        for event in registry.provenance(fp):
            tx, block_no = event["tx"], event["block"]
            where = f"Block {block_no}" if block_no is not None else "Pending (not yet mined)"
            if "signature" not in tx:
                sig, cls = "Not signed (access log)", "neutral"
            elif not key:
                sig, cls = "Signed (simulated HMAC). Enter the practitioner key to verify.", "neutral"
            elif not key_ok:
                sig, cls = "Not checked: the key entered is not this practitioner's.", "neutral"
            elif verify_signature(tx, key):
                sig, cls = "✓ Signature verified with the practitioner key.", "ok"
            else:
                sig, cls = "✕ SIGNATURE DOES NOT VERIFY: this transaction was changed after signing.", "bad"
            heading, body = tx_summary(tx)
            if tx.get("type") == "ACCESS":
                heading = f"Access request {pill(tx.get('decision') == 'GRANTED', 'GRANTED', 'DENIED')}"
            else:
                heading = esc(heading)
            items.append(
                f'<div class="tl-item k-{esc(str(tx.get("type", "NOTE")))}{" pending" if block_no is None else ""}">'
                f'<div class="tl-meta">{esc(where)} · {esc(str(tx.get("timestamp", "")))}</div>'
                f'<div class="tl-title">{heading}</div><div class="tl-body">{esc(body)}</div>'
                f'<div class="tl-sig {cls}">{esc(sig)}</div></div>'
            )
        st.markdown('<div class="tl">' + "".join(items) + "</div>", unsafe_allow_html=True)
        with st.expander("Full transaction details"):
            for event in registry.provenance(fp):
                show_tx(event["tx"])

    with tab_cert:
        st.caption("In the spirit of Verisart. Enter the practitioner key on the Access & consent page to have "
                   "the signature verified on the certificate.")
        cert = registry.certificate(fp, key)
        cert_html = certificate_frame_html(cert)
        st.download_button(
            "Download certificate (HTML)", data=cert_html,
            file_name=f"jejak-warisan-certificate-{cert['content_id'][:16]}.html",
            mime="text/html", type="primary", use_container_width=True,
        )
        components.html(cert_html, height=1250, scrolling=True)

    with tab_commit:
        st.caption(
            "Like a Numbers Protocol commit: a signed record of something that happened to the "
            "asset later. Needs the Practitioner role and this record's practitioner key."
        )
        if state.get("consent") == "Anonymous":
            st.warning("This record is anonymous. Do not put the practitioner's name in a commit.")
        with st.form("commit_form", clear_on_submit=True):
            event_type = st.selectbox("Event", COMMIT_TYPES)
            description = st.text_area("Description *")
            counterparty = st.text_input(
                "Counterparty (optional)", help="e.g. the translator, exhibition venue or new custodian",
            )
            if st.form_submit_button("Sign and add COMMIT", type="primary", use_container_width=True):
                try:
                    registry.commit(fp, role, key, event_type, description, counterparty)
                    st.success("Signed COMMIT added to the pending pool. Mine a block to record it.")
                except (ValueError, PermissionError) as e:
                    st.error(str(e))

elif page == "Verify media":
    header("Verify media", "Check whether a file or text matches a registered record")
    st.write("Nothing you upload here is stored or added to the chain.")
    with st.form("verify_form"):
        v_upload = st.file_uploader("Upload a file")
        v_pasted = st.text_area("...or paste text")
        verify_clicked = st.form_submit_button("Verify", type="primary", use_container_width=True)

    if verify_clicked:
        content = v_upload.getvalue() if v_upload is not None else v_pasted.encode("utf-8")
        try:
            fp, status, record = registry.verify(content)
            st.write("Fingerprint:")
            st.code(fp, language=None)
            if status == "registered":
                st.success(f"MATCH: registered in block {record['registered_in_block']}.")
                record_card(record)
                st.markdown(
                    f"Media type: {record['media_type']}  \n"
                    f"Licence: {record['licence'] or '-'}  \n"
                    f"Registered: {record['registered_at']}"
                )
                if record["history"]:
                    st.caption("Change history (replayed): " + " | ".join(record["history"]))
            elif status == "pending":
                st.warning(
                    f"MATCH (pending): '{record['title']}' is waiting in the pending pool. "
                    "Mine a block to record it on the chain."
                )
            else:
                st.error("No matching record. This content has not been registered.")
        except ValueError as e:
            st.error(str(e))
        del content

elif page == "Access & consent":
    header("Access & consent", "Request access as a role, or manage a record as its practitioner")
    st.write(
        f"You are acting as **{role}** (change this in the sidebar). Each record's current state is "
        "worked out by replaying the mined chain. Old records are never overwritten. Decisions and "
        "changes go to the pending pool and take effect once mined."
    )
    with st.expander("Access rules"):
        for tier, roles in ACCESS_RULES.items():
            st.write(f"- **{tier}:** {', '.join(roles)}")
        st.write("- **Revoked consent:** Practitioner only, with this record's practitioner key")

    st.subheader("Practitioner key")
    with st.container(border=True):
        entered = st.text_input(
            "Practitioner key", value=st.session_state.practitioner_key, type="password",
            help="Needed to revoke or restore consent, change the access tier, record commits, "
                 "open a revoked record or verify signatures. Kept for this session only.",
        ).strip()
        if entered != st.session_state.practitioner_key:
            st.session_state.practitioner_key = entered
            st.rerun()  # refresh the sidebar status and every key check
        if key:
            st.caption(f"Key entered. Its public ID: `{public_id(key)}`. It is also used on "
                       "Provenance & certificate.")
        with st.expander("Demo keys for the sample records"):
            st.caption("Publicly known demo keys for the fictional samples. Real keys are secret.")
            for title, demo in st.session_state.demo_keys.items():
                st.caption(title)
                st.code(demo, language=None)

    fp, state = pick_record()
    record_card(state)
    if state["history"]:
        st.caption("Change history (replayed): " + " | ".join(state["history"]))

    if st.button("Request access", type="primary", use_container_width=True):
        tx = registry.request_access(fp, role, key)
        if tx["decision"] == "GRANTED":
            st.success(f"GRANTED: {tx['reason']}")
        else:
            st.error(f"DENIED: {tx['reason']}")
        st.caption("Decision logged as an ACCESS transaction in the pending pool.")

    st.subheader("Practitioner controls")
    if role != "Practitioner":
        st.info("Only the Practitioner role can change the access tier or revoke and restore consent.")
    else:
        if Registry.key_matches(state, key):
            st.success("Practitioner key verified for this record.")
        else:
            st.info("Enter this record's practitioner key in the Practitioner key box above to make changes.")
        with st.form("update_form"):
            new_tier = st.selectbox("Access tier", ACCESS_TIERS, index=ACCESS_TIERS.index(state["access_tier"]))
            new_revoked = st.radio(
                "Consent", ["Active", "Revoked"], index=1 if state["revoked"] else 0, horizontal=True
            ) == "Revoked"
            if st.form_submit_button("Record UPDATE", use_container_width=True):
                try:
                    tx = registry.update_record(fp, role, key, access_tier=new_tier, revoked=new_revoked)
                    st.success(f"Signed UPDATE added to the pending pool: {tx['change']}. Mine a block to apply it.")
                except (ValueError, PermissionError) as e:
                    st.error(str(e))

elif page == "Tamper demo":
    header("Tamper demo", "Edit a mined block without re-mining it and watch validation catch it")
    st.write(
        "The edited block keeps its old stored hash and Merkle root, so validation shows exactly "
        "which block no longer matches. Cards turn red from the tampered block onward, because "
        "every later block builds on it."
    )

    b_idx = st.selectbox(
        "Block", range(len(registry.chain)), format_func=lambda i: f"Block {i}",
        index=min(1, len(registry.chain) - 1),
    )
    st.markdown(chain_html(selected=b_idx), unsafe_allow_html=True)
    block = registry.chain[b_idx]
    t_idx = st.selectbox(
        "Transaction", range(len(block.transactions)),
        format_func=lambda i: f"#{i} · {block.transactions[i].get('type', 'NOTE')} · "
                              f"{block.transactions[i].get('title', block.transactions[i].get('data', block.transactions[i].get('event_type', '')))}",
    )
    tx = block.transactions[t_idx]
    field = st.selectbox("Field", list(tx))
    st.caption(f"Current value: {tx[field]}")
    new_value = st.text_input("New value", key=f"tamper_{b_idx}_{t_idx}_{field}")

    c1, c2 = st.columns(2)
    if c1.button("Tamper with block", type="primary", use_container_width=True):
        try:
            registry.tamper(b_idx, t_idx, field, new_value)
            st.rerun()
        except ValueError as e:
            st.error(str(e))
    if c2.button("Restore original chain", disabled=not registry.is_tampered, use_container_width=True):
        dropped = registry.restore_original()
        st.session_state.pop("last_mined", None)
        st.session_state.restored_msg = (
            "Original chain restored."
            + (f" {dropped} block(s) mined after tampering were discarded." if dropped else "")
        )
        st.rerun()
    if "restored_msg" in st.session_state:
        st.success(st.session_state.pop("restored_msg"))

    st.subheader("Validation result")
    show_validation(chain_valid, chain_problems)
    if registry.is_tampered:
        st.info(
            "Only the edited block fails its own checks: its transactions no longer match its Merkle "
            "root or its stored hash. Re-mining it would change that hash and break the link to the "
            "next block, which is why every later block is shown as untrusted. If you edited a signed "
            "transaction, Provenance & certificate also shows its signature failing when you enter "
            "the practitioner key."
        )
    with st.expander(f"Block {b_idx} details"):
        show_block(block)

elif page == "Dashboard":
    header("Dashboard", "What the registry holds, replayed from the chain")
    counts = registry.record_counts()
    st.caption("Mined records only, using each record's current state. Pending registrations are not counted until mined.")
    m1, m2, m3 = st.columns(3)
    m1.metric("Records", counts["total"])
    m2.metric("Blocks", len(registry.chain))
    m3.metric("Consent revoked", counts["revoked"])

    for field, label in [("ich_element", "Records by heritage element"),
                         ("access_tier", "Records by access tier"),
                         ("consent", "Records by consent type")]:
        st.subheader(label)
        df = pd.DataFrame({"Records": {disp(k): v for k, v in counts[field].items()}})
        st.bar_chart(df, horizontal=True, y_label="", x_label="Records", color="#0F4C4A")

footer()
