"""Stub so TripoSR's tsr.utils can be imported without rembg/numba (we segment ourselves; rembg would download extra model weights)."""
def new_session(*a, **k): raise RuntimeError("rembg intentionally disabled")
def remove(*a, **k): raise RuntimeError("rembg intentionally disabled")
