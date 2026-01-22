import streamlit as st
import os
import time
import speech_recognition as sr
import fitz  # PyMuPDF
from thefuzz import fuzz
import base64
import tempfile
import threading
from search_engine import SearchEngine
import config
from pptx import Presentation
from pptx.dml.color import RGBColor

# --- PAGE CONFIG ---
st.set_page_config(page_title="Professional File Search", page_icon="🔍", layout="wide", initial_sidebar_state="collapsed")

# --- ENHANCED CUSTOM STYLING ---
st.markdown("""
<style>
    /* Global Styles */
    .main {
        background: linear-gradient(135deg, #f5f7fa 0%, #e8ecf1 100%);
    }
    
    /* Header Styling */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 0.5rem;
        border-radius: 15px;
        margin-top: 2rem;
        margin-bottom: 2rem;
        box-shadow: 0 10px 30px rgba(102, 126, 234, 0.3);
    }
    
    .main-title {
        color: white;
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0;
        text-align: center;
    }
    
    .main-subtitle {
        color: rgba(255, 255, 255, 0.9);
        font-size: 1.1rem;
        text-align: center;
        margin-top: 0.5rem;
    }
    
    /* Search Input Styling */
    .stTextInput > div > div > input {
        border-radius: 12px;
        padding: 16px 20px;
        border: 2px solid #e0e7ff;
        background-color: white;
        font-size: 1rem;
        transition: all 0.3s ease;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #667eea;
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.2);
    }
    
    /* Search Card Styling */
    .search-card {
        background: white;
        padding: 24px;
        border-radius: 12px;
        border-left: 5px solid #667eea;
        margin-bottom: 16px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.08);
        transition: all 0.3s ease;
    }
    
    .search-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(0,0,0,0.12);
    }
    
    .file-path {
        color: #1e293b;
        font-weight: 600;
        font-size: 1.1rem;
        margin-bottom: 8px;
        display: flex;
        align-items: center;
    }
    
    .file-icon {
        color: #667eea;
        margin-right: 8px;
        font-size: 1.3rem;
    }
    
    .meta-text {
        color: #64748b;
        font-size: 0.9rem;
        margin-top: 8px;
        display: flex;
        gap: 16px;
        flex-wrap: wrap;
    }
    
    .meta-badge {
        background: #f1f5f9;
        padding: 4px 12px;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 500;
    }
    
    /* Button Styling */
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        color: white !important;
        border-radius: 12px !important;
        padding: 14px 28px !important;
        border: none !important;
        font-weight: 600 !important;
        font-size: 1rem !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3) !important;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4) !important;
    }
    
    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1e293b 0%, #334155 100%);
    }
    
    section[data-testid="stSidebar"] .element-container {
        color: white;
    }
    
    section[data-testid="stSidebar"] h1 {
        color: white;
        font-size: 1.5rem;
        font-weight: 700;
        padding-bottom: 1rem;
        border-bottom: 2px solid rgba(255,255,255,0.2);
    }
    
    /* Info Box */
    .sidebar-info {
        background: rgba(102, 126, 234, 0.2);
        padding: 16px;
        border-radius: 10px;
        border-left: 4px solid #667eea;
        margin: 16px 0;
    }
    
    /* Stats Container */
    .stats-container {
        background: white;
        padding: 16px 24px;
        border-radius: 12px;
        margin-bottom: 24px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        display: flex;
        align-items: center;
        gap: 12px;
    }
    
    .stats-icon {
        font-size: 1.5rem;
    }
    
    .stats-text {
        color: #64748b;
        font-size: 0.95rem;
    }
    
    .stats-number {
        color: #1e293b;
        font-weight: 700;
        font-size: 1.1rem;
    }
    
    /* Audio Input Compact */
    .stAudioInput {
        max-width: 180px;
    }
    
    .stAudioInput > div {
        padding: 8px !important;
    }
    
    /* Divider */
    hr {
        margin: 12px 0;
        border: none;
        border-top: 1px solid #e2e8f0;
    }
    
    /* Warning and Info Messages */
    .stAlert {
        border-radius: 10px;
        border-left-width: 5px;
    }
    
    /* Responsive Improvements */
    button {
        white-space: nowrap !important;
    }
    div[data-testid="column"] {
        min-width: fit-content !important;
    }
</style>
""", unsafe_allow_html=True)

import fitz  # PyMuPDF
from thefuzz import fuzz
import base64

@st.dialog("📄 Document Viewer", width="large")
def view_pdf_modal(file_path, page_num):
    try:
        with open(file_path, "rb") as f:
            base64_pdf = base64.b64encode(f.read()).decode('utf-8')
        
        # Embed PDF using iframe with page number fragment
        pdf_display = f'<iframe src="data:application/pdf;base64,{base64_pdf}#page={page_num}" width="100%" height="800px" type="application/pdf"></iframe>'
        st.markdown(pdf_display, unsafe_allow_html=True)
    except Exception as e:
        st.error(f"Failed to load PDF: {e}")

def open_local_file(fpath, query=None, page_num=1, highlight_content=None):
    """Opens a file. If PDF and query provided, highlights the text in a temp file first."""
    try:
        final_path = fpath
        
        if query and fpath.lower().endswith('.pdf'):
            doc = fitz.open(fpath)
            found_any = False
            
            # Prepare query for fuzzy matching - SPLIT into tokens
            query_tokens = query.lower().split()
            
            # Prepare query for fuzzy matching - SPLIT into tokens
            #query_tokens = query.lower().split()
            
            # Logic:
            # 1. Short Query (< 5 words): Try matching specific words (tokens).
            #    - If we find them, GREAT. We show those specific highlights.
            #    - If we DON'T find them (e.g. Paraphrased "heart aid"), we fallback to highlighting the stored content.
            # 2. Long Query (> 5 words): Skip tokens (prevents hanging). ALWAYS highlight the stored content.
            
            is_long_query = len(query_tokens) > 5
            found_tokens = False

            # --- STEP A: TOKEN MATCHING (Only for Short Queries) ---
            target_page_idx = max(0, page_num - 1)
            
            # Helper to get just the target page (safe check)
            pages_to_process = []
            if target_page_idx < len(doc):
                pages_to_process.append(doc[target_page_idx])

            if not is_long_query:
                for page in pages_to_process:
                    # 1. Exact Match
                    text_instances = page.search_for(query)
                    for inst in text_instances:
                        page.add_highlight_annot(inst)
                        found_tokens = True 
                        found_any = True

                    # 2. Fuzzy Token Match
                    words = page.get_text("words")
                    highlight_count = 0
                    for *bbox, word_text, block, line, word_idx in words:
                        if highlight_count > 50: break # Safety limit
                        if len(word_text) < 3: continue
                        word_lower = word_text.lower()
                        for token in query_tokens:
                            if len(token) < 3: continue
                            if fuzz.ratio(token, word_lower) >= 80:
                                page.add_highlight_annot(fitz.Rect(bbox))
                                found_tokens = True 
                                found_any = True
                                highlight_count += 1
                                break

            # --- STEP B: SEMANTIC CONTENT MATCHING ---
            should_highlight_content = is_long_query or (not found_tokens)

            if should_highlight_content and highlight_content:
                sentences = highlight_content.replace('.\n', '. ').replace('. ', '.[SPLIT]').split('[SPLIT]')
                best_sentences = []
                
                if not query_tokens:
                    best_sentences = [sentences[0]]
                else:
                    sent_scores = []
                    for sent in sentences:
                        sent_lower = sent.lower()
                        score = 0
                        for token in query_tokens:
                            if len(token) > 3 and token in sent_lower:
                                score += 1
                        sent_scores.append((score, sent))
                    
                    sent_scores.sort(key=lambda x: x[0], reverse=True)
                    if sent_scores and sent_scores[0][0] > 0:
                        top_score = sent_scores[0][0]
                        best_sentences = [s[1] for s in sent_scores if s[0] >= max(1, top_score - 1)]
                        best_sentences = best_sentences[:2]
                    else:
                        best_sentences = sentences[:1]

                for page in pages_to_process:
                    for target_sent in best_sentences:
                        target_clean = target_sent.strip()
                        if len(target_clean) < 5: continue
                        
                        text_instances = page.search_for(target_clean)
                        if not text_instances:
                            text_instances = page.search_for(target_clean[:50])
                        
                        for inst in text_instances:
                            page.add_highlight_annot(inst)
                            found_any = True
            
            if found_any:
                temp_dir = tempfile.gettempdir()
                timestamp = int(time.time())
                temp_path = os.path.join(temp_dir, f"highlighted_{timestamp}_{os.path.basename(fpath)}")
                doc.save(temp_path)
                doc.close()
                final_path = temp_path
            else:
                doc.close()

        # Open Logic: Modal for PDF, System Default for others
        if final_path.lower().endswith('.pdf'):
            view_pdf_modal(final_path, page_num)
        else:
            # Fallback for PPTs etc
            os.startfile(final_path)
            
        return True
    except Exception as e:
        st.error(f"Could not open file: {e}")
        return False

# --- SHARED ENGINE & BACKGROUND UPDATER ---
@st.cache_resource
def get_engine():
    """Initializes the engine and starts a SINGLE background thread for indexing."""
    eng = SearchEngine()
    
    def background_indexer():
        while True:
            try:
                # engine.update_index() returns True if new files were added
                eng.update_index()
            except Exception as e:
                print(f"Background Indexing Error: {e}")
            time.sleep(15) # Check every 15 seconds

    # Start the thread. Since this function is cached, this happens only once globally.
    thread = threading.Thread(target=background_indexer, daemon=True)
    thread.start()
    
    return eng

engine = get_engine()

# --- MAIN HEADER ---
st.markdown("""
<div class="main-header">
    <h1 class="main-title">🏥 Medical File Search</h1>
    <p class="main-subtitle">Search through your medical books and presentations</p>
</div>
""", unsafe_allow_html=True)

# --- INITIALIZE STATE ---
if 'results' not in st.session_state:
    st.session_state['results'] = []
if 'search_query' not in st.session_state:
    st.session_state['search_query'] = ""
if 'last_search_time' not in st.session_state:
    st.session_state['last_search_time'] = 0.0
if 'voice_key' not in st.session_state:
    st.session_state['voice_key'] = 0

# --- SEARCH AREA ---
col_search, col_mic, col_btn = st.columns([5, 3, 2])

with col_search:
    query_input = st.text_input("Search:", 
                               value=st.session_state['search_query'],
                               placeholder="🔍 Enter your clinical query (e.g., diabetes, cardiovascular disease)...",
                               label_visibility="collapsed")
    if query_input != st.session_state['search_query']:
        st.session_state['search_query'] = query_input

with col_mic:
    audio_data = st.audio_input("🎤", 
                               label_visibility="collapsed", 
                               key=f"v_search_{st.session_state['voice_key']}")
    
    if audio_data:
        # with st.spinner("🎙️ Processing Voice..."):
            try:
                recognizer = sr.Recognizer()
                with sr.AudioFile(audio_data) as source:
                    # Calibrate for 0.5 seconds to filter out background noise
                    recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    audio_raw = recognizer.record(source)
                    text = recognizer.recognize_google(audio_raw)
                    if text:
                        st.session_state['search_query'] = text
                        st.session_state['trigger_search'] = True
                        st.session_state['voice_key'] += 1
                        st.rerun()
            except Exception as e:
                st.error("⚠️")

with col_btn:
    submit_button = st.button("Search", type="primary", use_container_width=True)

# --- SEARCH EXECUTION ---
if submit_button or st.session_state.get('trigger_search'):
    st.session_state['trigger_search'] = False
    current_query = st.session_state['search_query'].strip()

    if current_query:
        if current_query.endswith('.'):
            current_query = current_query[:-1]

        if len(current_query) < 3:
            st.warning("⚠️ Please enter at least 3 characters.")
        else:
            current_time = time.time()
            if current_time - st.session_state.get('last_search_time', 0.0) >= 0.5:
                st.session_state['last_search_time'] = current_time
                with st.spinner(f"🔍 Searching for '{current_query}'..."):
                    start_time = time.time()
                    try:
                        # Use lock to ensure we don't search while background thread is updating
                        with engine.lock:
                            st.session_state['results'] = engine.search(current_query, top_k=10, mode='hybrid')
                        st.session_state['search_time'] = time.time() - start_time
                    except Exception as e:
                        st.error(f"❌ Search error: {e}")

# --- DISPLAY RESULTS ---
if st.session_state['results']:
    st.markdown(f"""
    <div class="stats-container">
        <span class="stats-icon">✅</span>
        <div>
            <div class="stats-text">Search Results</div>
            <div class="stats-number">{len(st.session_state['results'])} matches found in {st.session_state.get('search_time', 0):.3f} seconds</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    for i, res in enumerate(st.session_state['results']):
        with st.container():
            fname = os.path.basename(res['metadata']['path'])
            fpath = res['metadata']['path']
            pnum = res['metadata'].get('page', 1)
            
            # Determine file icon
            if fname.lower().endswith('.pdf'):
                file_icon = "📄"
            elif fname.lower().endswith(('.pptx', '.ppt')):
                file_icon = "📊"
            else:
                file_icon = "📁"
            
            st.markdown(f"""
            <div class="search-card">
                <div class="file-path">
                    <span class="file-icon">{file_icon}</span>
                    {fname}
                </div>
                <div class="meta-text">
                    <span class="meta-badge">📄 Page {pnum}</span>
                    <span class="meta-badge">🔍 {res['type']}</span>
                    <span class="meta-badge">⭐ Relevance: {res['score']:.2f}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Responsive result buttons: Give button 30% width, spacing rest
            col1, col2 = st.columns([3, 7])
            with col1:
                if st.button(f"📖 Open File", key=f"open_{i}", use_container_width=True):
                    open_local_file(fpath, st.session_state['search_query'], page_num=pnum, highlight_content=res.get('content'))
            
            st.markdown("<hr>", unsafe_allow_html=True)

elif st.session_state['search_query']:
    st.warning("⚠️ No results found. Try a different clinical term or keyword.")
else:
    st.info("💡 Enter a query above to start searching your medical library. You can use text input or voice search.")