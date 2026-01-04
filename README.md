# Akamai Knowledge Bot

This is a knowledge base chatbot that uses RAG (Retrieval Augmented Generation) to answer questions about uploaded documents.

## Setup Instructions

1. **Install dependencies:**
   ```bash
   uv pip install -r requirements.txt
   # or if using poetry
   poetry install
   ```

2. **Set up environment variables:**
   - Copy `.env.example` to `.env`:
     ```bash
     cp .env.example .env
     ```
   - Edit `.env` and add your API keys:
     - `GEMINI_API_KEY`: Your Google Gemini API key (required)
     - `API_KEY`: Your backend API key (optional, for production)

3. **Run the application:**
   - Start the backend server:
     ```bash
     python -m main
     ```
   - In another terminal, start the UI:
     ```bash
     python ui.py
     ```

## Features

- **Document Upload**: Upload .txt, .md, or .pdf files to build your knowledge base
- **Chat Interface**: Ask questions about your uploaded documents
- **API Key Protection**: Secure access with API key authentication

## API Key Configuration

The application uses two different API keys:
- `GEMINI_API_KEY`: Used to access Google's Gemini services for LLM and embeddings (can be provided via UI or environment)
- `API_KEY`: Used to authenticate requests to your backend (optional for development)

If `API_KEY` is not set, the application runs in development mode without backend authentication.

**Important**: The Gemini API key can be provided directly in the UI. You do not need to set it in environment variables, though you can if you prefer.