import streamlit as st
from pymongo import MongoClient
import datetime

# ==========================================
# 1. 資料庫連接設定
# ==========================================
# 注意：上傳到 Streamlit Cloud 時，請將 localhost 改為 MongoDB Atlas 的連接字串
MONGO_URI = "mongodb://localhost:27017/" 
client = MongoClient(MONGO_URI)
db = client["chatbotDB"]
facts_collection = db["facts"]
messages_collection = db["messages"]

# ==========================================
# 2. 頁面設定與狀態管理
# ==========================================
st.set_page_config(page_title="群組知識聊天室", layout="wide")

if "entered" not in st.session_state:
    st.session_state.entered = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "group" not in st.session_state:
    st.session_state.group = ""

# ==========================================
# 3. 登入界面 (對應原 app.js [1])
# ==========================================
if not st.session_state.entered:
    st.title("👋 歡迎來到群組知識庫")
    with st.form("login_form"):
        username = st.text_input("你的名字...")
        group = st.text_input("群組名稱...")
        submit = st.form_submit_button("開始")
        
        if submit:
            if username.strip() and group.strip():
                st.session_state.username = username
                st.session_state.group = group
                st.session_state.entered = True
                st.rerun()
            else:
                st.error("請輸入完整的名稱與群組！")

# ==========================================
# 4. 聊天室界面 (對應原 ChatRoom.js [2] 與 server.js [3])
# ==========================================
else:
    user = st.session_state.username
    group = st.session_state.group

    # 側邊欄：顯示該群組的知識庫 (對應原 [2] 的左側資料庫)
    st.sidebar.title(f"📚 {group} 的知識庫")
    facts = facts_collection.find({"group": group})
    fact_list = [f["text"] for f in facts]
    for f in fact_list:
        st.sidebar.write(f"- {f}")
    
    if st.sidebar.button("登出"):
        st.session_state.entered = False
        st.rerun()

    # 主畫面：聊天區
    st.title(f"💬 {group} 聊天室")
    st.caption(f"登入身分：{user}")

    # 讀取歷史訊息 (模擬 Socket.io 的即時感)
    chat_container = st.container()
    
    # 取得該群組所有訊息
    msgs = messages_collection.find({"group": group}).sort("_id", 1)
    
    with chat_container:
        for m in msgs:
            with st.chat_message("user" if m["sender"] == user else "assistant"):
                st.write(f"**{m['sender']}**: {m['text']}")

    # 聊天輸入框
    if prompt := st.chat_input("輸入訊息..."):
        # 1. 儲存使用者的訊息
        msg_data = {"group": group, "sender": user, "text": prompt, "timestamp": datetime.datetime.now()}
        messages_collection.insert_one(msg_data)

        # 2. 處理邏輯 (對應原 [2] 的 sendMessage 邏輯)
        if prompt.startswith("加入："):
            # 新增知識 (對應原 [3] 的 /facts POST)
            fact_text = prompt.replace("加入：", "").strip()
            facts_collection.update_one(
                {"group": group, "text": fact_text}, 
                {"$set": {"group": group, "text": fact_text}}, 
                upsert=True
            )
            bot_res = f"已加入知識 - {fact_text}"
        else:
            # 尋找知識庫是否有匹配 (對應原 [2] 的 database.find 邏輯)
            # 簡單匹配：檢查輸入文字是否包含知識庫中的關鍵字
            match = None
            for f in fact_list:
                if f.split(" ")[0] in prompt: # 簡單模擬原程式碼的 split(" ")[0] 邏輯
                    match = f
                    break
            
            if match:
                bot_res = f"我知道！{match}"
            else:
                bot_res = "我還不知道這個，可以用『加入：』來教我。"

        # 3. 儲存機器人的回應
        bot_data = {"group": group, "sender": "機器人", "text": bot_res, "timestamp": datetime.datetime.now()}
        messages_collection.insert_one(bot_data)
        
        st.rerun()