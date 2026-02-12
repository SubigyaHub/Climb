import streamlit as st
from streamlit_option_menu import option_menu
import pandas as pd
import sqlite3
import plotly.graph_objects as go
import time
import random
import hashlib
from datetime import datetime
from openai import OpenAI
import PyPDF2

# --- 1. CONFIG & VISUALS ---
st.set_page_config(page_title="Climb", page_icon="🧗", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    /* GLOBAL THEME */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        background-color: #FFFFFF !important;
        color: #111827 !important;
    }

    /* COOL IMAGE HOVER EFFECT (GAMING STYLE) */
    .cool-img {
        width: 100%;
        height: 250px;
        object-fit: cover;
        border-radius: 20px;
        transition: transform 0.3s ease, box-shadow 0.3s ease;
        border: 2px solid #F3F4F6;
    }
    .cool-img:hover {
        transform: scale(1.03);
        box-shadow: 0 10px 30px rgba(37, 99, 235, 0.3);
        border-color: #2563EB;
    }

    /* XP BAR */
    .xp-container {
        background-color: #E5E7EB;
        border-radius: 10px;
        height: 20px;
        width: 100%;
        margin-top: 5px;
    }
    .xp-fill {
        background: linear-gradient(90deg, #2563EB, #9333EA);
        height: 100%;
        border-radius: 10px;
        text-align: right;
        padding-right: 5px;
        color: white;
        font-size: 12px;
        line-height: 20px;
        font-weight: bold;
    }

    /* FEATURE CARDS IN DASHBOARD */
    .feature-card {
        background: white;
        padding: 20px;
        border-radius: 15px;
        border: 1px solid #E5E7EB;
        text-align: center;
        transition: 0.2s;
        height: 100%;
        cursor: pointer;
    }
    .feature-card:hover {
        border-color: #2563EB;
        transform: translateY(-5px);
        box-shadow: 0 5px 15px rgba(0,0,0,0.05);
    }

    /* GEN Z QUOTE BOX */
    .quote-box {
        background: linear-gradient(135deg, #F0F9FF, #E0F2FE);
        border-left: 5px solid #2563EB;
        padding: 20px;
        border-radius: 10px;
        margin-bottom: 20px;
        font-style: italic;
        color: #0369A1;
    }

    /* BUTTONS */
    .stButton>button {
        background: linear-gradient(90deg, #2563EB, #4F46E5);
        color: white; border: none; padding: 10px 20px; border-radius: 10px; font-weight: 700; width: 100%;
    }
    .stButton>button:hover { transform: scale(1.02); }

    /* PANIC BUTTON */
    .panic-btn {
        position: fixed; bottom: 30px; right: 30px; z-index: 9999;
        background: #EF4444; color: white; padding: 15px; border-radius: 50%;
        box-shadow: 0 5px 20px rgba(239, 68, 68, 0.4); 
        font-size: 24px; cursor: pointer; animation: pulse 2s infinite;
    }
    @keyframes pulse { 0% {transform: scale(1);} 50% {transform: scale(1.1);} 100% {transform: scale(1);} }
</style>
""", unsafe_allow_html=True)

# --- 2. DATABASE ---
def init_db():
    conn = sqlite3.connect('climb_platinum.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (email TEXT PRIMARY KEY, password_hash TEXT, nickname TEXT, avatar TEXT, linkedin TEXT, target_job TEXT, xp INTEGER)''')
    conn.commit()
    conn.close()

def hash_pass(password): return hashlib.sha256(password.encode()).hexdigest()

def register_user(email, password, nickname, avatar):
    conn = sqlite3.connect('climb_platinum.db')
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users VALUES (?, ?, ?, ?, '', '', 100)", (email, hash_pass(password), nickname, avatar))
        conn.commit()
        return True
    except: return False
    finally: conn.close()

def login_user(email, password):
    conn = sqlite3.connect('climb_platinum.db')
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE email=? AND password_hash=?", (email, hash_pass(password)))
    return c.fetchone()

def update_xp(email, amount):
    conn = sqlite3.connect('climb_platinum.db')
    c = conn.cursor()
    c.execute("UPDATE users SET xp = xp + ? WHERE email=?", (amount, email))
    conn.commit()
    conn.close()

init_db()

# --- 3. AI ENGINE ---
def ask_gpt(prompt, system_role="You are a Gen Z career hype-man and expert coach."):
    if st.session_state.api_key:
        try:
            client = OpenAI(api_key=st.session_state.api_key)
            res = client.chat.completions.create(model="gpt-4o", messages=[{"role": "system", "content": system_role}, {"role": "user", "content": prompt}])
            return res.choices[0].message.content
        except: return "⚠️ Error: Check API Key."
    return "🔒 [DEMO MODE] Connect API Key in Profile."

def read_pdf(file):
    reader = PyPDF2.PdfReader(file)
    text = ""
    for page in reader.pages: text += page.extract_text()
    return text

# --- 4. SESSION ---
if 'user' not in st.session_state: st.session_state.user = None
if 'api_key' not in st.session_state: st.session_state.api_key = ""
if 'panic_mode' not in st.session_state: st.session_state.panic_mode = False
if 'generated_otp' not in st.session_state: st.session_state.generated_otp = None
if 'temp_user_data' not in st.session_state: st.session_state.temp_user_data = None
if 'daily_quote' not in st.session_state: st.session_state.daily_quote = "Loading motivation..."
if 'quote_fetched' not in st.session_state: st.session_state.quote_fetched = False

# --- 5. AUTHENTICATION ---
if not st.session_state.user:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<br><h1 style='text-align:center;'>CLIMB 🧗</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align:center; color:grey;'>Gamify your career. Get the job.</p>", unsafe_allow_html=True)
        
        tab1, tab2 = st.tabs(["🔐 Login", "📝 Register"])
        
        with tab1:
            l_e = st.text_input("Email", key="le")
            l_p = st.text_input("Password", type="password", key="lp")
            if st.button("Log In"):
                user = login_user(l_e, l_p)
                if user:
                    st.session_state.user = {"email": user[0], "nickname": user[2], "avatar": user[3], "linkedin": user[4], "target_job": user[5], "xp": user[6]}
                    st.rerun()
                else: st.error("Invalid credentials")

        with tab2:
            if not st.session_state.generated_otp:
                r_n = st.text_input("Nickname")
                r_e = st.text_input("Email")
                r_p = st.text_input("Password", type="password")
                r_a = st.selectbox("Choose Persona", ["🧙‍♂️ Tech Wizard", "🦈 Corporate Baddie", "🦄 Startup Founder", "🦁 Finance Lion"])
                
                if st.button("Send Code"):
                    if r_e and r_p:
                        otp = str(random.randint(1000, 9999))
                        st.session_state.generated_otp = otp
                        st.session_state.temp_user_data = (r_e, r_p, r_n, r_a)
                        st.success(f"📨 CODE SENT: {otp}")
            else:
                st.info(f"Code sent to email. (Demo: {st.session_state.generated_otp})")
                code = st.text_input("Enter 4-Digit Code")
                if st.button("Verify"):
                    if code == st.session_state.generated_otp:
                        d = st.session_state.temp_user_data
                        if register_user(d[0], d[1], d[2], d[3]):
                            st.success("Success! Login now.")
                            st.session_state.generated_otp = None
                    else: st.error("Wrong Code")
    st.stop()

# --- 6. MAIN APP ---

# GLOBAL PANIC BUTTON
st.markdown("""<div class="panic-btn" onclick="document.dispatchEvent(new CustomEvent('panicTrigger'));">🚨</div>
<script>document.addEventListener('panicTrigger', function() { window.parent.document.querySelector('button[kind="primary"]').click(); });</script>""", unsafe_allow_html=True)

if st.session_state.panic_mode:
    st.markdown("""<div style="background:#FEF2F2; border:2px solid red; padding:20px; border-radius:15px; text-align:center;">
    <h1 style="color:red; margin:0;">🚨 INTERVIEW MODE</h1></div>""", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1: st.info(f"🗣️ **Script:** Hi, I'm {st.session_state.user['nickname']}. I'm applying for {st.session_state.user['target_job']} because...")
    with c2: st.warning("🧠 **Cheat Sheet:**\n1. Smile\n2. Eye Contact\n3. 'What's the team's biggest goal?'")
    if st.button("EXIT PANIC MODE"): st.session_state.panic_mode = False; st.rerun()
    st.stop()

# TOP NAV
with st.container():
    c1, c2, c3 = st.columns([1, 4, 1])
    with c1:
        st.write(f"**{st.session_state.user['nickname']}**")
        st.caption(f"{st.session_state.user['avatar']} • Level {int(st.session_state.user['xp']/500) + 1}")
    with c2:
        selected = option_menu(None, ["Base Camp", "Training", "Network", "Toolkit", "Profile"], 
            icons=['house', 'joystick', 'globe', 'briefcase', 'person'], orientation="horizontal", default_index=0)
    with c3:
        st.text_input("🔍 Search...", placeholder="Type 'Events'...")

# === TAB 1: BASE CAMP ===
if selected == "Base Camp":
    # 1. Gen Z Quote (AI Powered)
    if not st.session_state.quote_fetched and st.session_state.api_key:
        st.session_state.daily_quote = ask_gpt("Give me a short, funny Gen Z career affirmation.")
        st.session_state.quote_fetched = True
    
    st.markdown(f"""
    <div class="quote-box">
        ✨ <b>Daily Vibe:</b> "{st.session_state.daily_quote}"
    </div>
    """, unsafe_allow_html=True)

    # 2. Hero Image (Small & Cool)
    st.markdown('<img src="https://images.unsplash.com/photo-1519834785169-98be25ec3f84?auto=format&fit=crop&w=1200&q=80" class="cool-img">', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    # 3. XP & Gamification
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("XP", st.session_state.user['xp'], "+50 Today")
    c2.metric("Streak", "3 Days", "🔥")
    c3.metric("Applications", "5", "Pending")
    c4.metric("Win Rate", "20%", "+2%")
    
    # Visual XP Bar
    curr_xp = st.session_state.user['xp']
    next_level = (int(curr_xp/500) + 1) * 500
    percent = min(100, int((curr_xp % 500) / 500 * 100))
    st.markdown(f"""
    <div class="xp-container">
        <div class="xp-fill" style="width: {percent}%;">{curr_xp} / {next_level} XP</div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

    # 4. Feature Grid (Quick Links)
    st.subheader("🚀 Quick Jump")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown('<div class="feature-card">📄<br><b>Resume</b><br><small>Beat the ATS</small></div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="feature-card">🎙️<br><b>Voice Dojo</b><br><small>Practice Talk</small></div>', unsafe_allow_html=True)
    with col3:
        st.markdown('<div class="feature-card">🌍<br><b>Events</b><br><small>Find Jobs</small></div>', unsafe_allow_html=True)
    with col4:
        st.markdown('<div class="feature-card">⚔️<br><b>SkillQuest</b><br><small>Earn XP</small></div>', unsafe_allow_html=True)
    
    # Hidden Panic Trigger
    if st.button("🚨 TRIGGER PANIC", type="primary"): st.session_state.panic_mode = True; st.rerun()

# === TAB 2: TRAINING ===
elif selected == "Training":
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### ⚔️ SkillQuest")
        st.info("Earn XP by answering technical questions.")
        q = {"q": "What is the Big O of Binary Search?", "a": "O(log n)", "opt": ["O(n)", "O(log n)", "O(1)"]}
        st.write(f"**Q:** {q['q']}")
        ans = st.radio("Select:", q['opt'])
        if st.button("Submit Answer"):
            if ans == q['a']:
                st.balloons()
                st.success("Correct! +50 XP")
                # Update XP in Session (and DB in real app)
                st.session_state.user['xp'] += 50
            else: st.error("Wrong.")

    with c2:
        st.markdown("### 🎙️ Voice Dojo")
        st.info(f"Mock Interview for: **{st.session_state.user['target_job'] or 'General Role'}**")
        st.write("AI: 'Tell me about a time you failed.'")
        audio = st.audio_input("Record Answer")
        if audio:
            st.success("Analyzing...")
            if st.button("Get Feedback"):
                fb = ask_gpt("Analyze this answer. Be professional.")
                st.write(fb)

# === TAB 3: NETWORK ===
elif selected == "Network":
    st.subheader("🌍 Opportunity Radar")
    
    c1, c2 = st.columns([2, 1])
    with c1:
        st.markdown("### 📡 Live Opportunity Scan")
        query = st.text_input("What are you looking for?", "Remote Internships 2026")
        
        if st.button("Scan Internet (AI)"):
            with st.spinner(f"Scanning 14 job boards for '{query}'..."):
                time.sleep(2) # Simulate network request
                # Use AI to simulate "Real Time" results based on today's date
                today = datetime.now().strftime("%B %d, %Y")
                results = ask_gpt(f"Generate 3 realistic job postings or events for '{query}' as if today is {today}. Include Company, Role, and Link.")
                st.success("Found 3 Fresh Opportunities!")
                st.markdown(results)
    
    with c2:
        st.markdown("### 🤝 My CRM")
        st.dataframe(pd.DataFrame([{"Name": "Recruiter A", "Status": "Draft"}, {"Name": "Alumni B", "Status": "Sent"}]))

# === TAB 4: TOOLKIT ===
elif selected == "Toolkit":
    st.subheader("🧬 Career Lab")
    tab1, tab2 = st.tabs(["Resume Scanner", "Cover Letter"])
    
    with tab1:
        pdf = st.file_uploader("Upload PDF Resume")
        desc = st.text_area("Job Description")
        if pdf and desc and st.button("Analyze"):
            text = read_pdf(pdf)
            with st.spinner("Analyzing..."):
                res = ask_gpt(f"Score this resume (0-100) for this job: {desc}. Resume: {text[:2000]}")
                st.write(res)
                st.progress(0.7)
    
    with tab2:
        if st.button("Generate Cover Letter"):
            st.text_area("Draft", ask_gpt("Write a cover letter."))

# === TAB 5: PROFILE ===
elif selected == "Profile":
    st.subheader("👤 My Persona")
    
    c1, c2 = st.columns(2)
    with c1:
        # Persona Settings
        new_nick = st.text_input("Nickname", st.session_state.user['nickname'])
        new_job = st.text_input("Target Job (e.g. PM, Analyst)", st.session_state.user['target_job'])
        new_avatar = st.selectbox("Update Avatar", ["🧙‍♂️ Tech Wizard", "🦈 Corporate Baddie", "🦄 Startup Founder", "🦁 Finance Lion"], index=0)
        
        if st.button("Save Profile"):
            st.session_state.user['nickname'] = new_nick
            st.session_state.user['target_job'] = new_job
            st.session_state.user['avatar'] = new_avatar
            st.success("Profile Updated!")
            st.rerun()

    with c2:
        st.info("🔑 **AI Access**")
        key = st.text_input("OpenAI API Key", type="password", value=st.session_state.api_key)
        if st.button("Connect"): 
            st.session_state.api_key = key
            st.success("Connected!")
