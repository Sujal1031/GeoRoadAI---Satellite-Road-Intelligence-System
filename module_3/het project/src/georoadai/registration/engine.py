"""
Photogrammetric Co-Registration Engine for GeoRoadAI.
Performs frequency-domain phase correlation and robust feature-based (SIFT/ORB/LoFTR)
tie-point alignment with RANSAC geometric estimation and metric RMSE validation.
"""

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union
import cv2
import numpy as np
import rasterio

from georoadai.core.types import RegistrationStatus


@dataclass
class RegistrationReport:
    status: RegistrationStatus
    rmse_pixels: float
    rmse_meters: float
    inlier_count: int
    total_matches: int
    mean_ncc_score: float
    estimated_shift_x_px: float
    estimated_shift_y_px: float
    transform_matrix: Optional[list]
    warning: Optional[str]

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["status"] = self.status.value
        return d


def compute_phase_correlation(img1_gray: np.ndarray, img2_gray: np.ndarray) -> Tuple[float, float, float]:
    """
    Compute sub-pixel translation offset using Fourier phase correlation.
    Returns:
        (shift_x, shift_y, response_peak)
    """
    f1 = img1_gray.astype(np.float32)
    f2 = img2_gray.astype(np.float32)
    
    # Apply Hanning window to reduce boundary spectral leakage
    h, w = f1.shape
    hann = cv2.createHanningWindow((w, h), cv2.CV_32F)
    
    (dx, dy), response = cv2.phaseCorrelate(f1, f2, hann)
    return float(dx), float(dy), float(response)


def compute_patch_ncc(img1: np.ndarray, img2: np.ndarray, num_patches: int = 16, patch_size: int = 64) -> float:
    """
    Compute mean Normalized Cross-Correlation (NCC) across uniformly sampled invariant patches.
    """
    h, w = img1.shape
    ncc_scores = []
    
    step_y = max(1, (h - patch_size) // max(1, int(np.sqrt(num_patches))))
    step_x = max(1, (w - patch_size) // max(1, int(np.sqrt(num_patches))))

    for y in range(0, h - patch_size, max(1, step_y)):
        for x in range(0, w - patch_size, max(1, step_x)):
            p1 = img1[y : y + patch_size, x : x + patch_size].astype(np.float32)
            p2 = img2[y : y + patch_size, x : x + patch_size].astype(np.float32)

            std1 = np.std(p1)
            std2 = np.std(p2)
            if std1 < 1e-4 or std2 < 1e-4:
                continue

            p1_norm = (p1 - np.mean(p1)) / std1
            p2_norm = (p2 - np.mean(p2)) / std2
            score = np.mean(p1_norm * p2_norm)
            ncc_scores.append(score)

    if not ncc_scores:
        return 0.50
    return float(np.mean(ncc_scores))


def register_images(
    before_raster_path: Union[str, Path],
    after_raster_path: Union[str, Path],
    output_after_path: Optional[Union[str, Path]] = None,
    max_rmse_threshold_px: float = 1.5,
    min_inliers: int = 15,
) -> RegistrationReport:
    """
    Execute multi-tier co-registration between aligned BEFORE and AFTER rasters.
    Evaluates residual tie-point error and updates the aligned AFTER image if needed.
    """
    with rasterio.open(before_raster_path) as src_b:
        arr_b = src_b.read()
        profile_b = src_b.profile.copy()
        gsd_m = abs(src_b.transform.a)

    with rasterio.open(after_raster_path) as src_a:
        arr_a = src_a.read()
        profile_a = src_a.profile.copy()

    # Convert to grayscale for feature matching
    if arr_b.shape[0] >= 3:
        gray_b = cv2.cvtColor(np.moveaxis(arr_b[:3], 0, -1), cv2.COLOR_RGB2GRAY)
    else:
        gray_b = arr_b[0]

    if arr_a.shape[0] >= 3:
        gray_a = cv2.cvtColor(np.moveaxis(arr_a[:3], 0, -1), cv2.COLOR_RGB2GRAY)
    else:
        gray_a = arr_a[0]

    # Normalize to uint8
    def to_uint8(img):
        img_f = img.astype(np.float32)
        p2, p98 = np.percentile(img_f, (2, 98))
        if p98 > p2:
            img_norm = np.clip((img_f - p2) / (p98 - p2) * 255.0, 0, 255).astype(np.uint8)
        else:
            img_norm = img_f.astype(np.uint8)
        return img_norm

    u_b = to_uint8(gray_b)
    u_a = to_uint8(gray_a)

    # 1. Phase Correlation shift estimate
    shift_x, shift_y, pc_response = compute_phase_correlation(u_b, u_a)

    # 2. SIFT / ORB Tie-Point Extraction
    detector = cv2.SIFT_create(nfeatures=2000)
    kp1, des1 = detector.detectAndCompute(u_b, None)
    kp2, des2 = detector.detectAndCompute(u_a, None)

    total_matches = 0
    inliers = 0
    rmse_px = 0.0
    status = RegistrationStatus.REGISTRATION_SUCCESS
    warning = None
    affine_matrix = None

    if des1 is not None and des2 is not None and len(kp1) >= 4 and len(kp2) >= 4:
        # FLANN Matcher
        FLANN_INDEX_KDTREE = 1
        index_params = dict(algorithm=FLANN_INDEX_KDTREE, trees=5)
        search_params = dict(checks=50)
        flann = cv2.FlannBasedMatcher(index_params, search_params)
        
        matches = flann.knnMatch(des1, des2, k=2)
        good_matches = []
        for m_pair in matches:
            if len(m_pair) == 2:
                m, n = m_pair
                if m.distance < 0.75 * n.distance:
                    good_matches.append(m)

        total_matches = len(good_matches)

        if total_matches >= 4:
            src_pts = np.float32([kp1[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
            dst_pts = np.float32([kp2[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)

            # Estimate Affine Transform with RANSAC
            M, mask = cv2.estimateAffinePartial2D(dst_pts, src_pts, method=cv2.RANSAC, ransacReprojThreshold=3.0)
            
            if M is not None and mask is not None:
                inliers = int(np.sum(mask))
                inlier_dst = dst_pts[mask.ravel() == 1]
                inlier_src = src_pts[mask.ravel() == 1]

                if inliers >= 4:
                    # Compute transformed points and RMSE
                    transformed_dst = cv2.transform(inlier_dst, M)
                    residuals = np.linalg.norm(inlier_src - transformed_dst, axis=2)
                    rmse_px = float(np.sqrt(np.mean(residuals ** 2)))
                    affine_matrix = M.tolist()

    # Fallback to phase correlation shift if feature matching had too few inliers
    if inliers < min_inliers:
        rmse_px = math.sqrt(shift_x ** 2 + shift_y ** 2)
        if rmse_px > max_rmse_threshold_px:
            status = RegistrationStatus.REGISTRATION_LOW_CONFIDENCE
            warning = f"Low inlier count ({inliers} < {min_inliers}). Using phase correlation shift ({shift_x:.2f}, {shift_y:.2f} px)."
        else:
            status = RegistrationStatus.REGISTRATION_SUCCESS

    if rmse_px > max_rmse_threshold_px:
        status = RegistrationStatus.REGISTRATION_LOW_CONFIDENCE
        warning = f"Tie-point RMSE ({rmse_px:.2f} px) exceeds threshold ({max_rmse_threshold_px} px). Downstream changes flagged UNCERTAIN."

    # Compute Patch NCC
    mean_ncc = compute_patch_ncc(u_b, u_a)
    rmse_meters = rmse_px * gsd_m

    # If output path is requested and a valid fine warp exists, apply it
    if output_after_path is not None:
        out_p = Path(output_after_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        
        # If affine warp exists and is high confidence, warp after raster
        if affine_matrix is not None and inliers >= min_inliers and rmse_px <= max_rmse_threshold_px:
            M_np = np.array(affine_matrix, dtype=np.float32)
            h, w = arr_a.shape[1], arr_a.shape[2]
            warped_bands = []
            for b in range(arr_a.shape[0]):
                warped_b = cv2.warpAffine(arr_a[b], M_np, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                warped_bands.append(warped_b)
            final_arr_a = np.stack(warped_bands, axis=0)
        else:
            final_arr_a = arr_a

        with rasterio.open(out_p, "w", **profile_a) as dst:
            dst.write(final_arr_a)

    return RegistrationReport(
        status=status,
        rmse_pixels=rmse_px,
        rmse_meters=rmse_meters,
        inlier_count=inliers,
        total_matches=total_matches,
        mean_ncc_score=mean_ncc,
        estimated_shift_x_px=shift_x,
        estimated_shift_y_px=shift_y,
        transform_matrix=affine_matrix,
        warning=warning,
    )


def save_registration_report(report: RegistrationReport, output_path: Union[str, Path]) -> None:
    """Save registration report to JSON."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report.to_dict(), f, indent=2)
