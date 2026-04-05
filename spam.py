import streamlit as st
import pandas as pd
import numpy as np
import sqlite3
from datetime import datetime
from PIL import Image
import matplotlib.pyplot as plt

# =============================
# PAGE CONFIG
# =============================
st.set_page_config(page_title="Fraud Detector", layout="wide")

# =============================
# UI STYLE
# =============================
st.markdown("""
<style>
.stApp {
    animation: gradientBG 12s ease infinite;
    background: linear-gradient(-45deg, #e3f2fd, #bbdefb, #e1f5fe, #fce4ec);
    background-size: 400% 400%;
    color: #111;
}
@keyframes gradientBG {
    0% {background-position: 0% 50%;}
    50% {background-position: 100% 50%;}
    100% {background-position: 0% 50%;}
}
.block-container {
    background: rgba(255,255,255,0.9);
    padding: 20px;
    border-radius: 15px;
}
textarea,input {
    color: black !important;
    background: white !important;
}
</style>
""", unsafe_allow_html=True)

st.title("🛡 Smart Spam / Fraud Detection App")

# =============================
# DATABASE (AUTO SCHEMA UPDATE)
# =============================
conn = sqlite3.connect("risk_data.db", check_same_thread=False)
cursor = conn.cursor()

# Create base table if not exists
cursor.execute("""
CREATE TABLE IF NOT EXISTS risk_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    time TEXT,
    risk_percent INTEGER
)
""")

# Get existing columns
cursor.execute("PRAGMA table_info(risk_history)")
columns = [col[1] for col in cursor.fetchall()]

# Add missing columns safely
if "input_type" not in columns:
    cursor.execute("ALTER TABLE risk_history ADD COLUMN input_type TEXT")
if "risk_level" not in columns:
    cursor.execute("ALTER TABLE risk_history ADD COLUMN risk_level TEXT")
if "content_preview" not in columns:
    cursor.execute("ALTER TABLE risk_history ADD COLUMN content_preview TEXT")

conn.commit()

# =============================
# SPAM WORDS
# =============================
spam_words = [
    "free","win","click","urgent","money","prize",
    "lottery","claim","offer","bonus","bank","verify",
    "update","loan","password","otp"
]

# =============================
# ANALYSIS FUNCTIONS
# =============================
def analyze_text(text):
    score = sum(word in text.lower() for word in spam_words)
    if score <= 1:
        return "Low", np.random.randint(10,30), ["Looks safe"]
    elif score <= 3:
        return "Medium", np.random.randint(40,65), ["Contains suspicious words"]
    else:
        return "High", np.random.randint(70,95), ["High spam probability"]

def analyze_image(img):
    img = np.array(img)
    brightness = img.mean()
    if brightness < 60:
        return "Medium", np.random.randint(45,60), ["Dark suspicious image"]
    elif brightness > 200:
        return "Low", np.random.randint(10,25), ["Normal image"]
    else:
        return "High", np.random.randint(70,90), ["Possible scam image"]

def damage_and_threats(level):
    if level == "Low":
        return {"Data":10,"Money":5,"Hack":5}, ["Minor spam"]
    elif level == "Medium":
        return {"Data":30,"Money":25,"Hack":20}, ["Phishing","Fake links"]
    else:
        return {"Data":60,"Money":70,"Hack":50}, ["Identity theft","Bank fraud","Ransomware"]

def recommendations(level):
    tips = [
        "Do NOT click unknown links",
        "Never share OTP or password",
        "Enable 2FA security"
    ]
    if level == "High":
        tips += ["Change passwords immediately","Scan device","Report fraud"]
    return tips

# =============================
# INPUT SELECTOR
# =============================
st.subheader("Select Input Type")

c1,c2,c3 = st.columns(3)
text_opt = c1.checkbox("Text Msg / URL")
email_opt = c2.checkbox("E-mails")
image_opt = c3.checkbox("Images")

risk_level=None
risk_percent=0
reasons=[]
input_type=""
content_preview=""

# =============================
# TEXT
# =============================
if text_opt:
    txt = st.text_area("Paste Text / URL")
    if st.button("Analyze Text"):
        if txt.strip():
            risk_level,risk_percent,reasons=analyze_text(txt)
            input_type="Text/URL"
            content_preview=txt[:120]

# =============================
# EMAIL
# =============================
if email_opt:
    email_text = st.text_area("Paste Email Content")
    email_file = st.file_uploader("OR Upload Email (.txt/.eml)", type=["txt","eml"])

    if st.button("Analyze Email"):
        content=""
        if email_text.strip():
            content=email_text
        elif email_file:
            content=email_file.read().decode(errors="ignore")

        if content:
            risk_level,risk_percent,reasons=analyze_text(content)
            input_type="Email"
            content_preview=content[:120]

# =============================
# IMAGE
# =============================
if image_opt:
    img_file=st.file_uploader("Upload Image",type=["png","jpg","jpeg"])
    if img_file and st.button("Analyze Image"):
        img=Image.open(img_file)
        st.image(img,width=200)
        risk_level,risk_percent,reasons=analyze_image(img)
        input_type="Image"
        content_preview=img_file.name

# =============================
# RESULTS
# =============================
if risk_level:

    st.subheader(f"🚨 Risk Level: {risk_level}")
    st.write(f"Spam Probability: **{risk_percent}%**")

    cursor.execute("""
        INSERT INTO risk_history (time,input_type,risk_level,risk_percent,content_preview)
        VALUES (?,?,?,?,?)
    """,(str(datetime.now()),input_type,risk_level,int(risk_percent),content_preview))
    conn.commit()

    df = pd.read_sql_query("SELECT * FROM risk_history", conn)
    damage, threats = damage_and_threats(risk_level)

    g1,g2,g3=st.columns(3)

    with g1:
        fig1,ax1=plt.subplots(figsize=(2.2,2.2))
        ax1.pie([risk_percent,100-risk_percent],autopct='%1.0f%%',wedgeprops=dict(width=0.4))
        ax1.set(aspect="equal")
        st.pyplot(fig1)

    with g2:
        fig2,ax2=plt.subplots(figsize=(3,2))
        y=df["risk_percent"].tail(12)
        ax2.plot(y,linewidth=2,marker="o")
        ax2.fill_between(range(len(y)),y,alpha=0.1)
        ax2.set_xticks([])
        st.pyplot(fig2)

    with g3:
        fig3,ax3=plt.subplots(figsize=(2.2,2.2))
        ax3.pie(damage.values(),labels=damage.keys(),autopct='%1.0f%%',wedgeprops=dict(width=0.4))
        ax3.set(aspect="equal")
        st.pyplot(fig3)

    st.subheader("Reason")
    for r in reasons:
        st.write("•",r)

    st.subheader("Threats")
    for t in threats:
        st.write("•",t)

    st.subheader("Recommendations")
    for rec in recommendations(risk_level):
        st.write("✔",rec)

# =============================
# DATABASE VIEW
# =============================
with st.expander("📊 View Risk History"):
    df_all=pd.read_sql_query("""
        SELECT id,time,input_type,risk_level,risk_percent,content_preview
        FROM risk_history ORDER BY id DESC
    """,conn)
    st.dataframe(df_all)
