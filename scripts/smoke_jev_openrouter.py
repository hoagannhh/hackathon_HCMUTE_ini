"""Test Jev trên OpenRouter bằng một request mẫu.

Cài thư viện: python -m pip install httpx python-dotenv
Thêm vào .env: OPENROUTER_API_KEY=your_openrouter_api_key
Chạy từ thư mục gốc: python scripts/smoke_jev_openrouter.py

Tài liệu: https://openrouter.ai/docs/guides/community/jev-tutorial
"""

import json
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv


def main() -> int:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        print("Thiếu OPENROUTER_API_KEY. Hãy thêm key OpenRouter vào .env.")
        return 1

    payload = {
        "model": os.getenv("OPENROUTER_MODEL", "~typesafe/jev-latest"),
        "state": {"user_request": "Summarize invoice #101 without changing any records."},
        "questions": {
            "is_read_only": {
                "type": "noul",
                "instructions": "Does the user request only read existing data?",
                "criteria": {
                    "true": "The request only reads or summarizes existing data.",
                    "false": "The request creates, changes, or deletes data.",
                },
            },
        },
    }

    try:
        response = httpx.post(
            "https://openrouter.ai/api/alpha/decisions",
            headers={"Authorization": f"Bearer {api_key}"},
            json=payload,
            timeout=30.0,
        )
        response.raise_for_status()
        result = response.json()
        answers = result.get("answers") if isinstance(result, dict) else None
        if not isinstance(answers, dict) or "is_read_only" not in answers:
            print("OpenRouter phản hồi nhưng không trả về answers.is_read_only hợp lệ.")
            return 1
    except httpx.HTTPStatusError as exc:
        print(f"Test thất bại: HTTP {exc.response.status_code}")
        print(exc.response.text.replace(api_key, "[REDACTED]")[:2000])
        return 1
    except httpx.RequestError:
        print("Không kết nối được OpenRouter hoặc request đã hết thời gian chờ.")
        return 1
    except ValueError:
        print("OpenRouter trả về phản hồi không phải JSON hợp lệ.")
        return 1

    print("Thành công: API key gọi được Jev trên OpenRouter.")
    print(json.dumps(answers, ensure_ascii=False, indent=2))
    print("Usage:", json.dumps(result.get("usage", {}), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
