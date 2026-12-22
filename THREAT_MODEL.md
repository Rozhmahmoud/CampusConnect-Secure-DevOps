# CampusConnect threat model

## Data-flow and trust boundaries
Student browser (untrusted) → Flask routes and validation (application trust boundary) → SQLite database (data boundary). Session cookie travels between browser and Flask. Admin dashboard is a privileged route. Fernet key is held in local environment configuration, separate from the database.

## STRIDE analysis
| Threat | STRIDE | Likelihood | Impact | Risk | Decision / control |
|---|---|---:|---:|---:|---|
| Attacker impersonates a student using guessed password | Spoofing | 3 | 4 | 12 | Mitigate: password hashing, rate limiting, secure session |
| User changes another user's booking ID or URL | Tampering / Information Disclosure | 3 | 4 | 12 | Mitigate: bookings query is scoped to session user ID |
| SQL injection through email or form input | Tampering | 2 | 5 | 10 | Mitigate: parameterized SQL and allowlist validation |
| Student opens admin dashboard | Elevation of Privilege | 3 | 4 | 12 | Mitigate: server-side RBAC decorator |
| Browser embeds page in malicious frame | Spoofing / Tampering | 2 | 3 | 6 | Mitigate: X-Frame-Options DENY |
| Login endpoint is flooded with guesses | Denial of Service | 3 | 3 | 9 | Mitigate: basic rate limit; production needs shared limiter |
| Phone data exposed from database file | Information Disclosure | 2 | 4 | 8 | Mitigate: Fernet field encryption and separate key |
| Application exception reveals internal details | Information Disclosure | 2 | 4 | 8 | Mitigate: generic error page and server-side logging |

Likelihood and impact use a 1–5 classroom scale; risk = likelihood × impact.
