"""
IntelDrop entry point.

Run the development server:

    python run.py

Configuration is read from environment variables (see .env.example):
    INTELDROP_DB    path to the SQLite file
    GROQ_API_KEY    Groq API key (optional; enables AI summaries)
    SECRET_KEY      Flask session secret
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
