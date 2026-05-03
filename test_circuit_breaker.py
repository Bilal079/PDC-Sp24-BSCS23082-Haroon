import asyncio
import httpx
import time

BASE_URL = "http://localhost:8080"

async def fire_request(client: httpx.AsyncClient, i: int) -> dict:
    start = time.monotonic()
    try:
        resp = await client.post(
            f"{BASE_URL}/api/ask",
            json={"prompt": f"Test prompt {i}"},
            timeout=15.0,
        )
        elapsed = time.monotonic() - start
        data = resp.json()
        student_id = resp.headers.get("X-Student-ID", "MISSING")
        return {
            "request": i,
            "status": resp.status_code,
            "source": data.get("source"),
            "circuit": data.get("circuit_state"),
            "elapsed_s": round(elapsed, 2),
            "X-Student-ID": student_id,
        }
    except Exception as e:
        elapsed = time.monotonic() - start
        return {"request": i, "error": str(e), "elapsed_s": round(elapsed, 2)}


async def run_demo():
    print("=" * 60)
    print("PDC Assignment 2 — Circuit Breaker Demo")
    print("=" * 60)
    print()
    print("Phase 1: Firing 6 requests to a downed LLM API...")
    print("  Requests 1-3 → will fail slowly (hitting timeout)")
    print("  Requests 4-6 → circuit trips; fail INSTANTLY with fallback")
    print()

    async with httpx.AsyncClient() as client:
        for i in range(1, 7):
            result = await fire_request(client, i)
            tag = ""
            if result.get("source") == "fallback" and i <= 3:
                tag = "  ← FAST FALLBACK (circuit open!)"
            elif i > 3:
                tag = "  ← instant rejection" if result.get("elapsed_s", 99) < 1.0 else ""
            print(f"  Request {i}: {result}{tag}")

        print()
        print("Phase 2: Checking circuit status...")
        resp = await client.get(f"{BASE_URL}/api/circuit-status")
        print(f"  {resp.json()}")

        print()
        print(f"Phase 3: Waiting 12s for HALF-OPEN recovery window...")
        await asyncio.sleep(12)

        print()
        print("Phase 4: One probe request in HALF-OPEN state...")
        result = await fire_request(client, 99)
        print(f"  Probe result: {result}")

        resp = await client.get(f"{BASE_URL}/api/circuit-status")
        print(f"  Circuit status after probe: {resp.json()}")

        print()
        print("Phase 5: Health check (must always return 200)...")
        resp = await client.get(f"{BASE_URL}/api/health")
        print(f"  Health: {resp.json()} | Status: {resp.status_code}")

    print()
    print("=" * 60)
    print("Demo complete.")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(run_demo())