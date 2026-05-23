import logging
import re

logger = logging.getLogger("skill")


def run(args: dict) -> dict:
    """Process text: summarize, extract, format, or transform."""
    operation = args.get("operation", "summarize")
    text = args.get("text", args.get("content", ""))

    try:
        if operation == "summarize":
            if not text:
                return {"success": False, "result": None, "error": "text is required for summarize"}
            sentences = re.split(r'(?<=[.!?])\s+', text.strip())
            max_sentences = args.get("max_sentences", 5)
            # Take first N sentences as extractive summary
            summary = " ".join(sentences[:max_sentences])
            if len(sentences) > max_sentences:
                summary += f" [...{len(sentences) - max_sentences} more sentences]"
            return {"success": True, "result": summary, "error": None}

        elif operation == "generate":
            # text generation is handled by LLM directly — return the input as-is with a note
            topic = args.get("topic", text)
            return {
                "success": True,
                "result": f"Content topic: {topic}\n(Use the LLM synthesis step to generate full content)",
                "error": None,
            }

        elif operation == "word_count":
            if not text:
                return {"success": False, "result": None, "error": "text is required"}
            words = len(text.split())
            chars = len(text)
            sentences = len(re.split(r'(?<=[.!?])\s+', text))
            return {"success": True, "result": {"words": words, "chars": chars, "sentences": sentences}, "error": None}

        elif operation == "extract_urls":
            urls = re.findall(r'https?://[^\s<>"]+', text)
            return {"success": True, "result": urls, "error": None}

        elif operation == "extract_emails":
            emails = re.findall(r'[\w.-]+@[\w.-]+\.\w+', text)
            return {"success": True, "result": emails, "error": None}

        elif operation == "to_bullet_points":
            if not text:
                return {"success": False, "result": None, "error": "text is required"}
            lines = [l.strip() for l in text.split('\n') if l.strip()]
            bullets = "\n".join(f"• {line}" for line in lines)
            return {"success": True, "result": bullets, "error": None}

        elif operation == "clean":
            cleaned = re.sub(r'\s+', ' ', text).strip()
            return {"success": True, "result": cleaned, "error": None}

        elif operation == "truncate":
            max_len = args.get("max_length", 500)
            result = text[:max_len] + ("..." if len(text) > max_len else "")
            return {"success": True, "result": result, "error": None}

        elif operation == "split_sentences":
            sentences = re.split(r'(?<=[.!?])\s+', text)
            return {"success": True, "result": sentences, "error": None}

        elif operation == "format_json":
            import json
            try:
                parsed = json.loads(text)
                return {"success": True, "result": json.dumps(parsed, indent=2), "error": None}
            except json.JSONDecodeError as e:
                return {"success": False, "result": None, "error": f"Invalid JSON: {e}"}

        else:
            return {"success": False, "result": None, "error": f"Unknown operation '{operation}'. Available: summarize, generate, word_count, extract_urls, extract_emails, to_bullet_points, clean, truncate, split_sentences, format_json"}

    except Exception as e:
        logger.error(f"text_processing failed: {e}")
        return {"success": False, "result": None, "error": str(e)}
