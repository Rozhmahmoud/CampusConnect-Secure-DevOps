# Evidence index

These screenshots were captured during the local CampusConnect demonstrations.

| File | What it demonstrates |
|---|---|
| RBAC_ON_403_Student_Blocked.webp | Student account is denied access to `/admin` (HTTP 403). |
| RBAC_OFF_Student_Accessed_Admin.webp | Temporary removal of `@admin_required` allows the student to see the admin dashboard. |
| RBAC_RESTORED_403.webp | Admin protection restored; student receives HTTP 403 again. |
| SECURITY_HEADERS_ON.webp | Response includes Content-Security-Policy and other security headers. |
| SECURITY_HEADERS_OFF.webp | Custom response headers are absent while the page still loads. |
| SECURITY_HEADERS_RESTORED_ON.webp | Response headers are present again after restoring the handler. |
| RATE_LIMIT_ON.webp | Repeated failed login attempts trigger the one-minute rate-limit message. |
| RATE_LIMIT_OFF.webp | With the local rate limiter disabled for the controlled test, the normal invalid-credentials message appears. |

The screenshots document controlled demonstrations on localhost using test data. The submitted application code must retain `@admin_required`, the `@app.after_request` security-header handler, and `RATE_LIMIT_ENABLED=true` in the developer's local `.env`.
