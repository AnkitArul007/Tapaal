---
name: add-signature-provider
description: How to add webhook signature verification for a new provider (e.g. Razorpay, Shopify, Slack, Standard Webhooks). Security-sensitive.
---

# Add a signature provider

Reference: `src/tapaal/signatures/github.py` (simple) and `stripe.py` (timestamped).

## Steps

1. **Read the provider's official docs** and note: header name, algorithm, exact signed
   message (raw body? `timestamp.body`? URL + body?), encoding (hex/base64), prefixes, timestamp tolerance.
   Put the docs URL in the module docstring.
2. **Add the enum value** in `src/tapaal/models/source.py` → `SignatureProvider` (lower-case value).
   It's stored as a string, so no migration is needed.
3. **Create** `src/tapaal/signatures/<provider>.py`:
   ```python
   HEADER = "x-razorpay-signature"  # lower-case!


   class RazorpayVerifier:
       def verify(self, *, secret: str, headers: dict[str, str], body: bytes) -> SignatureStatus:
           received = headers.get(HEADER)
           if not received:
               return SignatureStatus.MISSING
           expected = hmac_sha256_hex(secret, body)
           return (
               SignatureStatus.VALID
               if constant_time_equals(expected, received)
               else SignatureStatus.INVALID
           )
   ```
4. **Register** it in `VERIFIERS` in `src/tapaal/signatures/__init__.py`.
5. **Unit tests** in `tests/unit/test_signatures.py` (new `TestRazorpay` class): valid, wrong secret,
   tampered body, missing header, malformed header, expired timestamp (if applicable).
   Use the provider's documented test vector if they publish one.
6. **Docs:** README feature list, CHANGELOG `[Unreleased]`.

## Security checklist (mandatory)

- [ ] Compared with `constant_time_equals` / `hmac.compare_digest` — never `==`
- [ ] Verified over the **raw bytes** received, not re-serialized JSON
- [ ] Timestamp tolerance enforced if the provider signs a timestamp (replay protection)
- [ ] Malformed input returns `INVALID`, never raises
- [ ] Secret never logged or included in errors
- [ ] PR reviewed by 2 maintainers incl. Anshu (security owner)
