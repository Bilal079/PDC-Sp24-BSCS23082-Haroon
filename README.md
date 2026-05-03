Bilal Haroon | BSCS23082

What this implements:
Circuit Breaker pattern for protecting a FastAPI app from a failing LLM API.
Implements Problem 3 (Fault Tolerance) from Assignment 2.

Setup:
pip install fastapi uvicorn httpx pytest

Run the server:
uvicorn main:app --reload --port 8080

Run the demo:
python test_circuit_breaker.py

Expected output:
- Requests 1–3: slow failures (~5s each, hitting LLM timeout)
- Requests 4–6: instant 503 fallback responses (circuit is OPEN, no LLM call)
- After 10s: circuit enters HALF-OPEN, one probe allowed
- Health endpoint always returns 200 regardless of LLM state