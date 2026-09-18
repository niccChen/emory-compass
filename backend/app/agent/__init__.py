"""Source-grounded opportunity discovery agent."""
import os

# FAISS and PyTorch load separate OpenMP runtimes on macOS; bound native threads
# before either library loads to avoid oversubscription and runtime crashes.
os.environ.setdefault("OMP_NUM_THREADS", "1")
