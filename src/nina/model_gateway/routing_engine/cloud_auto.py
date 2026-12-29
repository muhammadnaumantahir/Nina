"""Model order for direct cloud routing. Paid OpenRouter model IDs are excluded."""

AUTO_MODELS = {
    "google_gemini": (),
    "groq": ("openai/gpt-oss-20b", "openai/gpt-oss-120b"),
    "openrouter": ("openrouter/free",),
    "zai": ("glm-4.7-flash", "glm-4.5-flash"),
    "cloudflare": ("@cf/meta/llama-3.1-8b-instruct",),
    "cerebras": ("gpt-oss-120b",),
    "nvidia": ("meta/llama-3.3-70b-instruct",),
    "cohere": ("command-r-08-2024",),
    "huggingface": ("Qwen/Qwen3-8B",),
}
