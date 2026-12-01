# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Run one small real structured OpenAI request without displaying credentials."""
from __future__ import annotations

import sys

from openai import APIConnectionError, APIStatusError, APITimeoutError, AuthenticationError, RateLimitError

from app.agent.llm_tools import LLMTools
from app.settings import Settings


def main() -> int:
    config = Settings()
    if not config.openai_api_key.strip():
        print("OpenAI is not configured. Set OPENAI_API_KEY in the repository's .env, then run make check-openai.")
        return 1
    if config.compass_llm_mode == "off":
        print("OpenAI is disabled. Set COMPASS_LLM_MODE=auto or required in .env, then retry.")
        return 1
    try:
        if not LLMTools(config).check_connection():
            print("OpenAI responded, but the structured connection check did not pass.")
            return 1
    except AuthenticationError:
        print("OpenAI rejected the API key. Check the key in .env and its project permissions.")
        return 1
    except RateLimitError:
        print("OpenAI reported a quota or rate limit. Check the project's billing, quota and limits, then retry.")
        return 1
    except APITimeoutError:
        print("The OpenAI connection timed out. Check your network and retry.")
        return 1
    except APIConnectionError:
        print("Could not reach OpenAI. Check your network/proxy and retry.")
        return 1
    except APIStatusError as exc:
        print(f"OpenAI returned HTTP {exc.status_code}. Check OPENAI_MODEL and model/structured-output access.")
        return 1
    except Exception:
        print("OpenAI did not return a valid structured result. Check model support and the installed SDK versions.")
        return 1
    print(f"OpenAI connection verified: {config.openai_model}; structured output passed. Restart make api after .env changes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
