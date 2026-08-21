from huggingface_hub import snapshot_download
from pathlib import Path

# Your Hugging Face dataset
REPO_ID = "het079/oscd100"

# Where to save it
OUTPUT_DIR = Path("OSCD100")

print("=" * 60)
print("OSCD100 DATASET DOWNLOADER")
print("=" * 60)

print(f"\nDataset : {REPO_ID}")
print(f"Output  : {OUTPUT_DIR.absolute()}")

try:
    local_path = snapshot_download(
        repo_id=REPO_ID,
        repo_type="dataset",
        local_dir=str(OUTPUT_DIR),
        local_dir_use_symlinks=False,
    )

    print("\nDOWNLOAD COMPLETE")
    print(f"Dataset saved to:\n{local_path}")

except Exception as e:
    print("\nDOWNLOAD FAILED")
    print(f"Error: {e}")
    