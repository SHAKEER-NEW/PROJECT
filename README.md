# Archived Files

This directory contains files that are no longer in use or have been replaced.

## Files in Archive

### `app_streamlit.py.bak`
**Status**: Archived (No longer used)
**Date Archived**: March 30, 2026
**Reason**: Project migrated from Streamlit to Flask web framework

**Migration Details:**
- **Old Framework**: Streamlit (stream-based UI)
- **New Framework**: Flask (HTTP-based web app)
- **Main App File**: `../app.py`

**Why the change?**
- Flask provides better control over routing and session management
- Better integration with JavaScript/AJAX for real-time chat
- More suitable for complex multi-step analysis pipelines
- Better performance for API-heavy applications

## How to Restore

If you need to restore the Streamlit version:
```bash
cp _archived/app_streamlit.py.bak ../app_streamlit.py
pip install streamlit>=1.28.0
streamlit run app_streamlit.py
```

## Git Notes

If using version control, you can safely delete this archive folder:
```bash
rm -r _archived
```

All archived code is still in your git history if needed.
## Environment Variables

Create a `.env` file and add:

GROQ_API_KEY=your_api_key_here
OPENAI_API_KEY=your_api_key_here
