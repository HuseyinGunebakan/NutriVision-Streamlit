import base64, io, threading
from pathlib import Path
import streamlit as st
from streamlit.components.v1 import declare_component
st.set_page_config(page_title="NutriVision",page_icon="🍓",layout="wide")
st.markdown("<style>.block-container{padding:3rem 0 0;max-width:none}</style>",unsafe_allow_html=True)
ui = declare_component("produce_lab", path=str(Path(__file__).parent/"ui"))

@st.cache_resource
def backend():
    from app import app
    return app, threading.Lock()

def dispatch(msg):
    app, lock = backend()
    url, data = msg["url"], msg.get("data")
    with lock, app.test_client() as client:
        if url == "/api/info":
            r = client.get(url)
        elif url == "/api/ask" and isinstance(data, dict):
            r = client.post(url,json=data)
        elif url in ("/api/scan?sample=apple","/api/scan?sample=banana"):
            r = client.post(url)
        elif url.startswith("/api/scan?sample=") and isinstance(data,str) and len(data)<=13333336:
            r = client.post("/api/scan",data={"image":(io.BytesIO(base64.b64decode(data,validate=True)),"upload.jpg")})
        else:
            raise ValueError("Invalid request")
        return dict(id=msg["id"],status=r.status_code,body=r.get_json())

last = st.session_state.get("result")
msg = ui(response=last,key="nutrivision",default=None)
if msg and msg["id"] != (last or {}).get("id"):
    try:
        st.session_state.result = dispatch(msg)
    except Exception:
        import traceback
        traceback.print_exc()
        st.session_state.result = dict(id=msg["id"],status=500,body={"error":"Request failed. Check Streamlit logs."})
    st.rerun()
