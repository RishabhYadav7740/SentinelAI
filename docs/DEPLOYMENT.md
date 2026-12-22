# Deployment

Once local tests pass and secrets are excluded, create the public GitHub repository SentinelAI under RishabhYadav7740 and push main.

Streamlit Community Cloud: choose frontend/app.py and Python 3.11. Configure GEMINI_API_KEY and GEMINI_MODEL using hosting secrets. For a read-only public demo set SENTINEL_READ_ONLY=1 and leave Gemini credentials unset. Storage may reset. Test session isolation and memory use before public release.

Vercel: import repository, choose deployment/vercel as root and Other as framework preset. Skip build command. After the Streamlit URL is verified, add it to the landing page. Verify hosted URLs before adding them to the README.

GitHub source repository is publicly available at https://github.com/RishabhYadav7740/SentinelAI. Verified live links: Streamlit https://sentinelai-rishabh.streamlit.app/ and Vercel https://sentinelai-rishabh.vercel.app/. Vercel is connected to the GitHub main branch with deployment/vercel as the root directory. The public application runs in evidence-only mode.



