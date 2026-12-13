1. Upload screenplay

Extract the text from PDF/DOCX.

Set `GEMINI_MODEL2` in `.env` to an alternate Gemini model to retry requests
when the primary `GEMINI_MODEL` returns HTTP 429 (quota/rate limit) or 503
(service unavailable). Without a configured fallback, the original error is
returned. Other errors are not retried with the alternate model.


2. Detect scenes

Identify scene boundaries and metadata.


3. Generate scene summaries

Use Gemini to summarize each scene independently.


4. Generate script-level summary

Combine scene summaries in screenplay order to create the complete story summary.


5. Generate embeddings

Embed detailed chunks and scene summaries. Store vectors and metadata in your local files folder.


6. Chat API

Build the index with `POST /api/v1/scripts/{script_id}/build-chat-index`, then
ask questions with `POST /api/v1/scripts/{script_id}/chat` using
`{"question": "What is the overall story?"}`. The index contains a generated
overall screenplay summary and its embedding as well as screenplay chunk
embeddings. Chat uses the summary and relevant chunks for both broad and
specific questions. Rebuild indexes created before the summary was added.

7. Signup API

Send `POST /api/v1/signup` with JSON containing `mail`, `role`, `first_name`,
`phone`, `gender`, `options1`, `options2`, `options3`, `experience`,
`quantity1`, and `quantity2`. `last_name` is optional. `options2` and
`options3` are arrays of strings; `phone`, `experience`, `quantity1`, and
`quantity2` are numbers. Each signup is saved to `files/signups/<signup_id>.json`.

8. Email OTP login

Configure `AUTH_SECRET` (a stable, random secret of at least 32 characters),
`SMTP_HOST`, `SMTP_PORT` (defaults to 587), `SMTP_USERNAME`, `SMTP_PASSWORD`,
and `SMTP_FROM` in the environment or `.env`. SMTP uses STARTTLS.

Send `POST /api/v1/send-mail` with `{"mail": "user@example.com"}`. Then send
`POST /api/v1/login` with `{"mail": "user@example.com", "otp": "012345"}`.
The OTP is a string so leading zeroes are preserved. Codes expire after 10
minutes, allow five incorrect attempts, and can be requested once per minute.
A successful login returns a bearer token valid for 30 days. Authentication
records are kept in a SQLite file under `files/users/<email hash>/`; OTPs and
session tokens are stored as hashes. These endpoints do not require a prior
signup, and the bearer token is not yet enforced by other endpoints.
