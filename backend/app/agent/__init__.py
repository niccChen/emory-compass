# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Source-grounded opportunity discovery agent."""
import os

# FAISS and PyTorch load separate OpenMP runtimes on macOS; bound native threads
# before either library loads to avoid oversubscription and runtime crashes.
os.environ.setdefault("OMP_NUM_THREADS", "1")
