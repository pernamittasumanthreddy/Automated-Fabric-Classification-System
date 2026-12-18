# Cached Inference & Uncertainty Guard

Caches loaded `.keras` models thread-safely, extracts top-3 predictions and 128-D embeddings in one pass, and flags low confidence or high Shannon entropy.
