# FastAPI reference

The local API is available at `http://127.0.0.1:8000`. Open the interactive [Swagger documentation](http://127.0.0.1:8000/docs) after starting the application.

## Endpoints

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/health` | Service health |
| GET | `/dashboard` | Transaction and anomaly counts |
| GET | `/transactions?limit=100` | Transaction records, limited to 1–1000 |
| GET | `/anomalies` | First 100 detected anomalies |
| POST | `/investigate` | Run the evidence workflow |
| POST | `/chat` | Retrieve document evidence and optionally generate a response |
| GET | `/documents` | List knowledge-base files |
| POST | `/documents/upload` | Upload a PDF, TXT or CSV file, up to 5 MB |
| DELETE | `/documents/{name}` | Remove an uploaded file |
| GET | `/investigations` | Local investigation history |
| GET | `/investigations/{identifier}` | View an investigation |
| GET | `/investigations/{identifier}/report` | Download its PDF |
| GET | `/evaluation` | Isolation Forest evaluation metrics |

## Investigation request

```json
{
  "question": "Why did payment failures increase on December 15?",
  "allow_llm": false
}
```

Send the JSON to `POST /investigate`. Questions must be between 1 and 1,000 characters. An optional session UUID selects the session's index and history context. The response includes the investigation identifier, collected evidence, candidate causes, verified findings, source documents, and agent execution events.

Use the returned identifier to download the report from `GET /investigations/{identifier}/report`.

Input validation errors return HTTP 400 or 422; an unknown investigation returns HTTP 404.

## Scope

The API is intended for the local demonstration. The hosted Streamlit app uses the shared service modules directly.

