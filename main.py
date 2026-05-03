import asyncio
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from circuit_breaker import CircuitBreaker, CircuitOpenError

# Circuit Breaker instance
llm_breaker = CircuitBreaker(
    failure_threshold=3,
    recovery_timeout=10.0,
    expected_exception=Exception,
)

LLM_API_URL = "http://localhost:9999/fake-llm"
LLM_TIMEOUT  = 5.0

# Lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    yield  # startup / shutdown hook placeholder

app = FastAPI(lifespan=lifespan)

# Middleware
@app.middleware("http")
async def add_student_id_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Student-ID"] = "BSCS23082"
    return response

# Internal async LLM caller
async def _call_llm_api(prompt: str) -> dict:
    """Makes the actual HTTP request to the LLM API."""
    async with httpx.AsyncClient(timeout=LLM_TIMEOUT) as client:
        response = await client.post(
            LLM_API_URL,
            json={"prompt": prompt},
        )
        response.raise_for_status()
        return response.json()

# Fallback response when LLM is unavailable
def _llm_fallback(prompt: str) -> dict:
    return {
        "source": "fallback",
        "answer": (
            "Our AI assistant is temporarily unavailable. "
            "Your work has been saved. Please try again in a few minutes."
        ),
        "circuit_state": llm_breaker.state.value,
    }

# API Endpoints
@app.post("/api/ask")
async def ask_llm(request: Request):
    """
    Ask the LLM a question.
    Protected by a Circuit Breaker — returns a fallback if the LLM is down.
    """
    body = await request.json()
    prompt = body.get("prompt", "")

    try:
        result = await llm_breaker.call(_call_llm_api, prompt)
        return JSONResponse({
            "source": "llm",
            "answer": result,
            "circuit_state": llm_breaker.state.value,
        })

    except CircuitOpenError as e:
        # Circuit is open — return fallback immediately, no LLM call made
        return JSONResponse(
            status_code=503,
            content=_llm_fallback(prompt) | {"reason": str(e)},
        )

    except Exception as e:
        # LLM call was attempted but failed — breaker recorded the failure
        return JSONResponse(
            status_code=503,
            content=_llm_fallback(prompt) | {"reason": f"LLM error: {str(e)}"},
        )

@app.get("/api/circuit-status")
async def circuit_status():
    """Inspect the current state of the circuit breaker."""
    return {
        "state": llm_breaker.state.value,
        "failure_count": llm_breaker._failure_count,
        "failure_threshold": llm_breaker.failure_threshold,
        "recovery_timeout_seconds": llm_breaker.recovery_timeout,
    }

@app.get("/api/health")
async def health():
    """Health check — always returns 200 even when LLM is down."""
    return {"status": "ok", "llm_circuit": llm_breaker.state.value}