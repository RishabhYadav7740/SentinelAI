# Deployment

SentinelAI uses GitHub as the source for its public deployments.

| Service | URL |
| --- | --- |
| Streamlit application | https://sentinelai-rishabh.streamlit.app/ |
| Vercel project website | https://sentinelai-rishabh.vercel.app/ |

## Streamlit Community Cloud

- Repository: `RishabhYadav7740/SentinelAI`
- Branch: `main`
- Entry point: `frontend/app.py`
- Python: 3.11

The app initializes its database, anomaly model and document index on startup when needed. Cloud storage may reset and session-specific data is not permanent.

Configure Gemini through the app's Secrets settings:

```toml
GEMINI_API_KEY = "your_api_key"
GEMINI_MODEL = "gemini-3.5-flash-lite"
SENTINEL_READ_ONLY = ""
```

The evidence-only public demo uses `SENTINEL_READ_ONLY = "1"`. Live Gemini testing has not been independently evaluated. Never commit credentials to Git.

## Vercel

- Repository: `RishabhYadav7740/SentinelAI`
- Branch: `main`
- Root directory: `deployment/vercel`
- Framework preset: Other
- Build command: none
- Output directory: `.`

This static landing page links to Streamlit and GitHub. No Gemini key or backend service is required in Vercel.

Pushing changes to the connected branch updates the deployments. Reboot the Streamlit application if a secrets change requires it.

