# UKH CampusConnect — SSD Project

A small Flask/SQLite campus event booking app built for local coursework demonstration. Use invented accounts and localhost only.

## Setup (Windows / VS Code)
1. Install Python 3.11+ and open this folder in VS Code.
2. Create and activate a virtual environment: `py -m venv venv` then `venv\Scripts\activate`.
3. Install packages: `pip install -r requirements.txt`.
4. Copy `.env.example` to `.env`. Generate two keys in the activated terminal:
   - `python -c "import secrets; print(secrets.token_urlsafe(48))"` for `SECRET_KEY`.
   - `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` for `FERNET_KEY`.
   Paste each generated value into the matching line in `.env`. Never share `.env`.
5. Run `python app.py`, then open `http://127.0.0.1:5000`.

## Admin account
Public registration always creates a `student` role. To promote your own test account, register and log in once, stop the server, then use a local SQLite tool or Python shell to update your own invented account: `UPDATE users SET role='admin' WHERE email='your-test-email@example.com';`. Restart the app and log in again. Do not provide a public admin registration field.

## Tests
Run `pytest -q`. Tests use a temporary database and disable CSRF only inside the test client.

## Security features
- Password hashing with Werkzeug; parameterized SQL; server-side allowlist validation.
- CSRF protection on forms; secure session cookie flags (Secure is enabled when deployed behind HTTPS).
- RBAC: student routes require login; `/admin` requires role `admin`.
- Per-user bookings query filters by the authenticated session user ID.
- Optional phone number is encrypted using Fernet; encryption key stays in `.env`.
- Response security headers, safe error pages, and server-side security logging.
- Login rate limiting: five failed attempts per source IP within 60 seconds (in-memory local demonstration only).

## Limitations to explain
The in-memory rate limiter resets on restart and is not shared across multiple workers; production should use a shared store and trusted proxy configuration. The demo uses a single local SQLite database. `SESSION_COOKIE_SECURE=false` is for localhost HTTP only; set it to `true` behind HTTPS.

## Demo checklist
1. Register two invented student accounts; each sees only their own bookings.
2. Student tries `/admin` and receives 403. Promote one test account locally to admin, log out/in, then `/admin` works.
3. Show response headers in browser developer tools.
4. Submit invalid registration input and show server-side validation.
5. Try six incorrect logins within one minute to demonstrate rate limiting.
6. Show the `phone_encrypted` database value differs from the entered phone number.

## AI-use note
Record the actual AI assistance used, what was accepted, and one mistake you independently found and corrected. Do not claim a test or demonstration was performed unless you performed it.

## Test coverage included in this submission
The pytest suite checks response security headers, authentication requirements, student/admin role separation, per-user booking isolation, logout, duplicate booking prevention, login rate limiting, phone-field encryption/decryption, and registration input validation. Run it from the project root with `pytest -v`.

## AI-use log (edit if needed to match your own demonstration)
- Assistance used: ChatGPT helped review Flask/Python code, troubleshoot local configuration, and prepare security-test cases. The developer used VS Code, Python, Flask, SQLite, Werkzeug, Flask-WTF, Fernet (`cryptography`), and pytest.
- Issue caught and corrected: the first packaged test folder did not include `tests/conftest.py`, so pytest could not reliably import `app.py` when the ZIP was tested without the developer's private `.env`. A test setup file has now been included to add the project root to the import path and provide test-only environment values. Re-run the tests locally before submission and report the actual result.
- No real student data or production credentials should be used. The submitted `.env.example` contains placeholders only.

## Three controlled OFF/ON demonstrations (localhost only)
Do these only on your own local test app with invented accounts, then restore the protection before saving/submitting:

1. **RBAC / Elevation of Privilege**
   - ON: log in as a student and open `/admin`; expected result is HTTP 403.
   - OFF demonstration: temporarily remove `@admin_required` immediately above `def admin():`, restart the local app, and open `/admin` as the same student; the dashboard becomes accessible. This demonstrates the authorization failure. Restore `@admin_required`, restart, and confirm 403 again.
   - Automated ON test: `test_student_cannot_access_admin`.
2. **Security response headers / clickjacking and content-type risks**
   - ON: inspect `/login` response headers in browser developer tools; `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and CSP should be present.
   - OFF demonstration: temporarily comment out the `@app.after_request` decorator and `security_headers` function, restart, and inspect the same response; those headers should be absent. Restore the function and verify they return.
   - Automated ON test: `test_security_headers`.
3. **Login rate limiting / brute-force attempts**
   - OFF demonstration: set `RATE_LIMIT_ENABLED=false` in local `.env`, restart, and submit more than five incorrect logins; requests should continue returning the normal invalid-credentials response.
   - ON: set `RATE_LIMIT_ENABLED=true`, restart, repeat with an invented account and the same client IP; after five failed attempts the next request should return HTTP 429 with the wait message.
   - Automated ON test: `test_login_rate_limit_blocks_sixth_failed_attempt`.

Never leave any of these protections disabled in the final submitted code. The final configuration must keep RBAC and security headers in place and `RATE_LIMIT_ENABLED=true`.


## Evidence
See the `evidence/` folder for the three controlled OFF/ON demonstrations and `evidence/README.md` for the screenshot index.
Project contribution: Ayan Hazhar contributed to the CampusConnect Secure DevOps project.
## CI/CD Pipeline

The project uses GitHub Actions to automate the security workflow.

- Run automated pytest tests.
- Build the Docker container image.
- Scan the image using Trivy.
- Publish the image to GitHub Container Registry after a successful push to main.
## Running with Docker

Build and start the application:

```bash
docker compose up --build

Stop the application:

docker compose down 
