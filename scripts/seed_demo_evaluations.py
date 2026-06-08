# scripts/seed_demo_evaluations.py
import os

import httpx


API = os.getenv("AI_CONTROL_PLANE_API", "http://localhost:8000")
REQUEST_TIMEOUT_SECONDS = int(os.getenv("AI_CONTROL_PLANE_TIMEOUT", "300"))


def main():
    response = httpx.post(
        f"{API}/platform/demo/seed-evaluations",
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    result = response.json()

    print("Seeded executive demo evaluation records.")
    print(f"Agents seeded: {result.get('agents_seeded', 0)}")
    print(f"Target pass rate: {result.get('target_pass_rate')}")

    for details in result.get("records", {}).values():
        print(f"  {details['agent_name']}: {details['records']} records")

    print("\nRefresh Streamlit and open Evaluation Dashboard.")


if __name__ == "__main__":
    main()
