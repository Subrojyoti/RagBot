import gradio as gr
import requests
import os

API_URL = "http://127.0.0.1:5000"

# In src/ui.py

def chat_function(message, history):
    if not message:
        return ""
    
    response = None  # 1. Initialize here to avoid UnboundLocalError in 'except'
    
    try:
        response = requests.post(
            f"{API_URL}/rag_chat",
            json={
                "query": message,
                "mode": "hybrid"
            },
            timeout=120
        )
        response.raise_for_status()
        
        # 2. Safely extract data and handle None
        data = response.json()
        bot_reply = data.get("response")
        
        if bot_reply is None:
            return "⚠️ Backend returned an empty response (null)."
            
        return str(bot_reply)  # 3. Ensure we always return a string
        
    except requests.exceptions.RequestException as e:
        # 4. safely check if response exists before accessing .text
        if response is not None:
            try:
                # Some server errors return JSON details, some just text
                return f"⚠️ Server Error: {response.text}"
            except Exception:
                pass # Fallback to the generic error below
                
        return f"⚠️ Error connecting to backend: {e}"

def upload_file(files):
    """
    Uploads a list of files to the backend.
    """
    if not files:
        return "No files selected."
    
    results = []
    for file_path in files:
        file_name = os.path.basename(file_path)
        try:
            with open(file_path, "rb") as f:
                response = requests.post(
                    f"{API_URL}/upload",
                    files={"file": (file_name, f)}
                )
            
            if response.status_code == 200:
                results.append(f"✅ {file_name}: Success")
            else:
                results.append(f"❌ {file_name}: {response.text}")
        except Exception as e:
            results.append(f"❌ {file_name}: Failed locally ({str(e)})")
            
    return "\n".join(results)

# --- Layout ---
# Move theme to launch() if you want to be strictly forward-compatible, 
# but defining it here usually works for 4.x/5.x
with gr.Blocks(title="Akamai Knowledge Bot") as demo:
    gr.Markdown("# 🧠 Akamai Knowledge Base")
    
    with gr.Tabs():
        # Tab 1: Chat Interface
        with gr.TabItem("💬 Chat"):
            # 🟢 FIXED: Removed 'type="messages"'
            chat_interface = gr.ChatInterface(
                fn=chat_function,
                examples=["Who is Lord Krishna ?", "Summarize the uploaded documents."],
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
                inputs=file_input,
                outputs=upload_output
            )

if __name__ == "__main__":
    # Pass theme here to fix the warning
    demo.launch(server_name="0.0.0.0", server_port=7860, theme=gr.themes.Soft())