"""CPU shim for `torchmcubes` (its CUDA extension fails to build on Python 3.14 / CUDA 13.5). Uses scikit-image marching cubes.
TripoSR flips the returned vertex columns with [2,1,0], so we return (k,j,i) order (reverse of skimage's index order) to preserve its convention."""
import numpy as np, torch
from skimage.measure import marching_cubes as _mc
def marching_cubes(vol, thresh):
    v, f, _, _ = _mc(vol.detach().cpu().numpy(), level=float(thresh))
    return torch.from_numpy(np.ascontiguousarray(v[:, ::-1])).float(), torch.from_numpy(np.ascontiguousarray(f)).long()
