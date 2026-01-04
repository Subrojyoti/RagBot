import gradio as gr
import requests
import os

API_URL = os.getenv("API_URL", "http://127.0.0.1:5000")

# In src/ui.py

def chat_function(message, history, backend_api_key=None, gemini_api_key=None):
    if not message:
        return ""
    
    response = None  # 1. Initialize here to avoid UnboundLocalError in 'except'
    
    try:
        headers = {}
        if backend_api_key:
            headers["Authorization"] = f"Bearer {backend_api_key}"
        if gemini_api_key:
            headers["X-Gemini-API-Key"] = gemini_api_key
        
        response = requests.post(
            f"{API_URL}/rag_chat",
            json={
                "query": message,
                "mode": "hybrid"
            },
            headers=headers,
            timeout=120
        )
        response.raise_for_status()
        
        # 2. Safely extract data and handle None
        data = response.json()
        bot_reply = data.get("response")
        
        if bot_reply is None:
            return "⚠️ Backend returned an empty response (null)."
            
        # Check if the response indicates missing API key
        bot_reply_str = str(bot_reply)
        if "GEMINI_API_KEY" in bot_reply_str and ("not set" in bot_reply_str or "missing" in bot_reply_str or "not provided" in bot_reply_str):
            return "❌ Error: Gemini API Key is required. Please enter your Gemini API Key in the input field above."
            
        return bot_reply_str  # 3. Ensure we always return a string
        
    except requests.exceptions.RequestException as e:
        # 4. safely check if response exists before accessing .text
        if response is not None:
            try:
                response_text = response.text
                # Check if the error is related to missing API key
                if "GEMINI_API_KEY" in response_text and ("not set" in response_text or "missing" in response_text or "not provided" in response_text or "Error with provided" in response_text):
                    return "❌ Error: Gemini API Key is required. Please enter your Gemini API Key in the input field above."
                else:
                    # Some server errors return JSON details, some just text
                    return f"⚠️ Server Error: {response_text}"
            except Exception:
                pass # Fallback to the generic error below
                
        return f"⚠️ Error connecting to backend: {e}"

def upload_file(files, backend_api_key=None, gemini_api_key=None):
    """
    Uploads a list of files to the backend.
    """
    if not files:
        return "No files selected."
    
    headers = {}
    if backend_api_key:
        headers["Authorization"] = f"Bearer {backend_api_key}"
    if gemini_api_key:
        headers["X-Gemini-API-Key"] = gemini_api_key
    
    results = []
    for file_path in files:
        file_name = os.path.basename(file_path)
        try:
            with open(file_path, "rb") as f:
                response = requests.post(
                    f"{API_URL}/upload",
                    files={"file": (file_name, f)},
                    headers=headers
                )
            
            if response.status_code == 200:
                results.append(f"✅ {file_name}: Success")
            else:
                response_text = response.text
                # Check if the error is related to missing API key
                if "GEMINI_API_KEY" in response_text and ("not set" in response_text or "missing" in response_text or "not provided" in response_text):
                    results.append(f"❌ {file_name}: Error - Gemini API Key is required. Please enter your Gemini API Key in the input field above.")
                else:
                    results.append(f"❌ {file_name}: {response_text}")
        except Exception as e:
            results.append(f"❌ {file_name}: Failed locally ({str(e)})")
            
    return "\n".join(results)

# --- Layout ---
# Move theme to launch() if you want to be strictly forward-compatible, 
# but defining it here usually works for 4.x/5.x
with gr.Blocks(title="Akamai Knowledge Bot") as demo:
    gr.Markdown("# 🧠 Akamai Knowledge Base")
    
    # API Key inputs
    backend_api_key_input = gr.Textbox(
        label="Backend API Key",
        type="password",
        placeholder="Enter your backend API key (optional)",
        interactive=True
    )
    
    gemini_api_key_input = gr.Textbox(
        label="Gemini API Key",
        type="password",
        placeholder="Enter your Gemini API key",
        interactive=True
    )
    
    with gr.Tabs():
        # Tab 1: Chat Interface
        with gr.TabItem("💬 Chat"):
            # 🟢 FIXED: Removed 'type="messages"'
            chat_interface = gr.ChatInterface(
                fn=chat_function,
                additional_inputs=[backend_api_key_input, gemini_api_key_input],
                examples=[["Who is Lord Krishna ?", None, None], ["Summarize the uploaded documents.", None, None]],
                description="Ask questions about your uploaded documents."
            )
            
        # Tab 2: Document Upload
        with gr.TabItem("📂 Upload Documents"):
            gr.Markdown("Upload **.txt**, **.md**, files to the Knowledge Graph.")
            
            with gr.Row():
                file_input = gr.File(
                    file_count="multiple",
                    file_types=[".txt", ".md", ".pdf"],
                    label="Select Documents"
                )
                upload_btn = gr.Button("Ingest Documents", variant="primary")
            
            upload_output = gr.Textbox(label="Upload Status", interactive=False)
            
            upload_btn.click(
                fn=upload_file,
                inputs=[file_input, backend_api_key_input, gemini_api_key_input],
                outputs=upload_output
            )

if __name__ == "__main__":
    # Pass theme here to fix the warning
    demo.launch(server_name="0.0.0.0", server_port=7860, theme=gr.themes.Soft())