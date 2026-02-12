import json
import os
from typing import List

# Prefer OpenRouter Deepseek if available
try:
    from openrouter_client import fetch_deepseek_explanation
    _HAS_OPENROUTER = True
except Exception:
    _HAS_OPENROUTER = False


class ConflictSummarizer:
    """Summarize conflicts and alternatives.

    This class no longer embeds a provider API key. It will use OpenRouter
    Deepseek when `OPENROUTER_API_KEY` is set in the environment. Otherwise it
    falls back to a local, deterministic summary generator (no external calls).
    """

    def __init__(self):
        pass

    def summarize_conflicts(self, conflicts: List, alternatives: List) -> str:
        """Return a short (4-6 lines) human-friendly summary.

        If OpenRouter is configured, forward to Deepseek for a polished answer.
        Otherwise return a local, safe summary string.
        """
        # Build a compact representation
        conflicts_text = json.dumps(conflicts, indent=2)
        alts_text = json.dumps(alternatives, indent=2)

        # If OpenRouter is available and configured, use it
        if _HAS_OPENROUTER and os.environ.get("OPENROUTER_API_KEY"):
            # Build small original/alternative objects expected by fetch_deepseek_explanation
            original = {"title": "Original Request", "conflicts": conflicts}
            # pick the top alternative for explanation if exists
            alt = alternatives[0] if alternatives else {"note": "No alternatives"}
            try:
                return fetch_deepseek_explanation(original, alt)
            except Exception as e:
                # fall through to local summary on any error
                print("OpenRouter call failed:", e)

        # Local fallback: create a concise plain-text summary
        lines = []
        lines.append("We could not schedule the requested event due to the following:")
        # List up to 3 main conflicts
        for idx, c in enumerate(conflicts[:3], 1):
            # Convert conflict (dict or string) to short line
            if isinstance(c, dict):
                desc = c.get('message') or str(c)
            else:
                desc = str(c)
            lines.append(f"{idx}. {desc}")

        if alternatives:
            lines.append("")
            lines.append("Suggested alternative slots are available. Example:")
            # Show up to 2 alternatives
            for alt in alternatives[:2]:
                if isinstance(alt, dict):
                    s = alt.get('start')
                    e = alt.get('end')
                    v = alt.get('venue')
                    lines.append(f" - {s} to {e} at {v}")
                else:
                    # handle tuple (event,cost,warnings)
                    if isinstance(alt, (list, tuple)):
                        ev = alt[0]
                        lines.append(f" - {ev.get('start')} to {ev.get('end')} at {ev.get('venue')}")
                    else:
                        lines.append(f" - {str(alt)}")
        else:
            lines.append("")
            lines.append("No valid alternatives were found within the search window.")

        lines.append("")
        lines.append("Please adjust the time or venue and try again, or accept one of the suggested slots.")

        # Return 4-6 lines if possible
        summary = "\n".join(lines)
        # Truncate to reasonable length
        return summary
