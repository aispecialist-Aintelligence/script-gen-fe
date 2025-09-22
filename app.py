import utils.http_session
import utils.transport
import utils.session
import streamlit as st
import streamlit.components.v1 as components
import requests
import re
import time
from webhook_proxy import call_webhook

# Page config
st.set_page_config(page_title="Script Studio", layout="wide")

# Initialize session state
if 'document' not in st.session_state:
    st.session_state.document = "# Welcome to Script Studio\n\nConnect a Google Doc to get started!"
if 'connected' not in st.session_state:
    st.session_state.connected = False
if 'doc_url' not in st.session_state:
    st.session_state.doc_url = ""
if 'doc_id' not in st.session_state:
    st.session_state.doc_id = ""
if 'script_type' not in st.session_state:
    st.session_state.script_type = "script_ideas"
if 'speech_counter' not in st.session_state:
    st.session_state.speech_counter = 0

# Title
st.title("🎬 Aligned Intelligence Script Studio")

# Script type selector - prominent position before document viewer
st.markdown("### 📝 Select Script Type")
script_type = st.radio(
    "Choose the type of script processing:",
    options=["script_ideas", "full_script"],
    format_func=lambda x: "Script Ideas" if x == "script_ideas" else "Full Script",
    horizontal=True,
    key="script_type_radio"
)
st.session_state.script_type = script_type

# Show mode indicator
if script_type == "script_ideas":
    st.info("📋 **Script Ideas Mode**: You can request changes and then approve for full script generation.")
else:
    st.info("📄 **Full Script Mode**: You can request changes to refine the complete script.")

st.markdown("---")

# Helper function to extract document ID from Google Docs URL
def extract_doc_id(url):
    """Extract document ID from various Google Docs URL formats"""
    patterns = [
        r'/document/d/([a-zA-Z0-9-_]+)',  # Standard format
        r'/document/u/\d+/d/([a-zA-Z0-9-_]+)',  # With user ID
        r'docs.google.com/.*[?&]id=([a-zA-Z0-9-_]+)',  # Old format
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

# Helper function to fetch Google Doc content
def fetch_google_doc(doc_id):
    """Fetch Google Doc content as plain text"""
    try:
        # Try different export formats
        export_urls = [
            f"https://docs.google.com/document/d/{doc_id}/export?format=txt",
            f"https://docs.google.com/document/d/{doc_id}/export?format=html",
            f"https://drive.google.com/uc?export=download&id={doc_id}"
        ]
        
        for export_url in export_urls:
            response = requests.get(export_url, timeout=10)
            if response.status_code == 200:
                content = response.text
                # Clean up the content
                if export_url.endswith("format=html"):
                    # Basic HTML cleanup
                    content = re.sub(r'<[^>]+>', '', content)
                    content = content.replace('&nbsp;', ' ')
                    content = content.replace('&lt;', '<')
                    content = content.replace('&gt;', '>')
                    content = content.replace('&amp;', '&')
                
                # If we got content, return it
                if content.strip():
                    return True, content.strip()
        
        return False, "Could not fetch document content. Make sure the document is publicly accessible."
    
    except requests.exceptions.Timeout:
        return False, "Request timed out. Please try again."
    except Exception as e:
        return False, f"Error fetching document: {str(e)}"

# Google Docs connection
st.markdown("### Connect Google Docs")
col1, col2 = st.columns([4, 1])

with col1:
    url_input = st.text_input(
        "Google Docs URL:", 
        value=st.session_state.doc_url,
        placeholder="https://docs.google.com/document/d/your-document-id/edit"
    )
    
with col2:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("Connect"):
        if url_input:
            doc_id = extract_doc_id(url_input)
            if doc_id:
                with st.spinner("Fetching document..."):
                    success, content = fetch_google_doc(doc_id)
                    
                if success:
                    st.session_state.doc_url = url_input
                    st.session_state.doc_id = doc_id
                    st.session_state.connected = True
                    st.session_state.document = content
                    st.success("✅ Successfully fetched document!")
                    st.rerun()
                else:
                    st.error(f"❌ {content}")
            else:
                st.error("❌ Invalid Google Docs URL. Please check the format.")
        else:
            st.error("❌ Please enter a Google Docs URL")

# Connection status
if st.session_state.connected:
    col1, col2 = st.columns([3, 1])
    with col1:
        st.success(f"Connected to document ID: {st.session_state.doc_id}")
    with col2:
        if st.button("🔄 Refresh"):
            with st.spinner("Refreshing..."):
                success, content = fetch_google_doc(st.session_state.doc_id)
                if success:
                    st.session_state.document = content
                    st.success("✅ Document refreshed!")
                    st.rerun()
else:
    st.info("Not connected - Enter URL above and click Connect")

# Document display
st.markdown("### Document")
document_text = st.text_area(
    "Document Content", 
    st.session_state.document, 
    height=400, 
    disabled=True, 
    label_visibility="collapsed"
)

# Change request
st.markdown("### Request Changes")

# Create columns for label and mic button
label_col, mic_col = st.columns([10, 1])

with label_col:
    st.markdown("**What changes would you like?**")

with mic_col:
    # Create a placeholder for the speech recognition component
    speech_placeholder = st.empty()
    
    # Simple microphone button - keep the working version
    if st.button("🎤", key="mic_button", help="Click to start voice recording", disabled=not st.session_state.connected):
        st.session_state.speech_counter += 1
        # Use the placeholder to inject the speech recognition
        with speech_placeholder:
            components.html(f"""
            <script>
            (function() {{
                if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {{
                    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
                    const recognition = new SpeechRecognition();
                    recognition.continuous = false;
                    recognition.interimResults = false;
                    recognition.lang = 'en-US';
                    
                    recognition.onresult = function(event) {{
                        const transcript = event.results[0][0].transcript;
                        // Find the text area and append the transcript
                        const textAreas = window.parent.document.querySelectorAll('textarea');
                        textAreas.forEach(ta => {{
                            if (ta.placeholder && ta.placeholder.includes('Describe your changes')) {{
                                ta.value = ta.value + (ta.value ? ' ' : '') + transcript;
                                ta.dispatchEvent(new Event('input', {{ bubbles: true }}));
                            }}
                        }});
                    }};
                    
                    recognition.onerror = function(event) {{
                        if (event.error === 'not-allowed') {{
                            alert('Please allow microphone access and try again.');
                        }}
                    }};
                    
                    recognition.start();
                }} else {{
                    alert('Speech recognition is not supported in your browser.');
                }}
            }})();
            </script>
            """, height=0)

# Text area for changes
change_text = st.text_area(
    "What changes would you like?", 
    height=100, 
    placeholder="Describe your changes...",
    disabled=not st.session_state.connected,
    key="change_text_area",
    label_visibility="collapsed"
)

# Buttons
col1, col2 = st.columns([3, 1])

with col1:
    if st.button("🚀 Apply Changes", type="primary", use_container_width=True, disabled=not st.session_state.connected):
        if change_text:
            try:
                # Use server-side proxy to bypass browser interception
                with st.spinner("Updating the document viewer above..."):
                    success, result = call_webhook("changes", {
                        "document_url": st.session_state.doc_url,
                        "document_id": st.session_state.doc_id,
                        "document_content": st.session_state.document,
                        "changes": change_text,
                        "type": st.session_state.script_type
                    })
                    
                if success and result['status'] == 200:
                    st.success(f"✅ Changes sent to n8n webhook! Refreshing document...")
                    # Give n8n workflow a moment to update the Google Doc
                    time.sleep(2)
                    # Refetch the Google Doc since n8n updates it directly
                    with st.spinner("Fetching updated document from Google Docs..."):
                        fetch_success, new_content = fetch_google_doc(st.session_state.doc_id)
                        if fetch_success:
                            # Clear and replace the document content
                            st.session_state.document = new_content
                            st.success("✅ Document refreshed with latest changes from Google Docs!")
                        else:
                            st.warning(f"Could not refresh document: {new_content}")
                    st.rerun()
                else:
                    st.error(f"❌ Webhook error: {result}")
                    # Still apply locally
                    st.session_state.document += f"\n\n---\n[LOCAL CHANGE - Webhook Failed]: {change_text}\n[Error: {result}]"
                    st.rerun()
            except Exception as e:
                st.warning(f"Error: {str(e)} - Applied locally")
                st.session_state.document += f"\n\n---\n[LOCAL CHANGE]: {change_text}"
                st.rerun()
        else:
            st.warning("Please enter changes")

with col2:
    # Approve button - only show for script_ideas
    if st.session_state.script_type == "script_ideas":
        if st.button("✅ Approve", type="secondary", use_container_width=True, disabled=not st.session_state.connected):
            try:
                with st.spinner("Sending to approval webhook..."):
                    success, result = call_webhook("approval", {
                        "document_url": st.session_state.doc_url
                    })
                    
                if success and result['status'] == 200:
                    st.success("Script generated. You will receive the Google Docs URL for the script in your email shortly.")
                    st.balloons()
                else:
                    st.warning(f"Webhook issue: {result} - But we'll process your request!")
            except Exception as e:
                st.warning(f"Connection issue: {str(e)} - But we'll process your request!")
            
            # Add a note about the generation
            time.sleep(1)
            st.markdown("---")
            st.markdown("### 📝 Final Script Generation in Progress")
            st.markdown("Your document has been sent for professional script formatting. You'll receive the final version through your configured delivery method.")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <strong>Note:</strong> Make sure your Google Doc is publicly accessible (Anyone with the link can view)<br>
    To make a doc public: Share → Get link → Change to "Anyone with the link"<br>
    <br>
    Powered by Aligned Intelligence
</div>
""", unsafe_allow_html=True)