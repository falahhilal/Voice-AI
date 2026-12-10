# Conversation fixes

This patch adds:
- Conversation history loaded separately for each appointment.
- Switching appointments loads that appointment's saved transcript; it does not erase it.
- Recent turns are sent to the LLM as conversation context.
- The system prompt explicitly mirrors English, Urdu script, and Roman Urdu.
- Provider failures are surfaced in the dashboard status instead of silently pretending the fallback is the LLM.

After applying this patch, restart the server and hard-refresh the browser (Ctrl+F5).

If the status says the LLM is unavailable, inspect the PowerShell window running Uvicorn. The server logs the provider error. Check the API key, provider model availability, and free-tier quota.

Existing transcripts are retained in the SQLite database. Each appointment's transcript is retrieved by appointment ID.
