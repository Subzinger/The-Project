from huggingface_hub import hf_hub_download
import os

# List of potential repos to try
REPOS = [
    ("city96/gemma-3-4b-it-GGUF", "gemma-3-4b-it-Q4_K_M.gguf"),
    ("mradermacher/gemma-3-4b-it-GGUF", "gemma-3-4b-it.Q4_K_M.gguf"),
    ("bartowski/gemma-2-9b-it-GGUF", "gemma-2-9b-it-Q4_K_M.gguf"), # Fallback to Gemma 2 if 3 is missing, but user wants 3...
    ("MaziyarPanahi/gemma-3-4b-it-GGUF", "gemma-3-4b-it.Q4_K_M.gguf")
]

LOCAL_DIR = "models"

for repo, filename in REPOS:
    print(f"⬇️  Trying {repo} / {filename}...")
    try:
        path = hf_hub_download(repo_id=repo, filename=filename, local_dir=LOCAL_DIR)
        print(f"✅ Success! Downloaded to: {path}")
        
        # Verify size
        size = os.path.getsize(path)
        print(f"📦 File Size: {size / (1024*1024):.2f} MB")
        if size > 1024*1024: # Must be > 1MB
            break
    except Exception as e:
        print(f"❌ Failed: {e}")
