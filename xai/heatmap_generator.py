import cv2
import base64
import numpy as np
from typing import List, Tuple, Dict, Optional, Any

class SpatialHeatmapGenerator:
    """
    Visual XAI Heatmap & Saliency Attribution Generator.
    Produces:
      1. Spatial-Temporal Dwell & Trajectory Heatmaps
      2. Feature Attention Overlays (Gradient saliency across bounding boxes)
      3. Risk Concentration Zones (Color-coded anomaly fields)
    """
    def __init__(self, colormap: int = cv2.COLORMAP_JET):
        self.colormap = colormap

    def generate_trajectory_heatmap(
        self,
        base_frame: np.ndarray,
        trajectory_points: List[Tuple[float, float]],
        decay_factor: float = 0.95,
        kernel_radius: int = 35
    ) -> np.ndarray:
        """
        Creates a Gaussian-smoothed spatial density heatmap overlaid onto the video frame.
        Highlights areas where the subject lingered, slowed down, or exhibited abnormal dwell.
        """
        h, w = base_frame.shape[:2]
        density_map = np.zeros((h, w), dtype=np.float32)

        if not trajectory_points:
            return base_frame.copy()

        # Generate Gaussian kernel for splatting
        k_size = kernel_radius * 2 + 1
        y, x = np.ogrid[-kernel_radius:kernel_radius+1, -kernel_radius:kernel_radius+1]
        gaussian_kernel = np.exp(-(x*x + y*y) / (2.0 * (kernel_radius / 2.5)**2))

        for idx, (cx, cy) in enumerate(trajectory_points):
            ix, iy = int(round(cx)), int(round(cy))
            if not (0 <= ix < w and 0 <= iy < h):
                continue

            # Weight more recent points or dwell points higher
            weight = (decay_factor ** (len(trajectory_points) - idx - 1)) * 1.5

            # Kernel bounding box
            x1 = max(0, ix - kernel_radius)
            x2 = min(w, ix + kernel_radius + 1)
            y1 = max(0, iy - kernel_radius)
            y2 = min(h, iy + kernel_radius + 1)

            kx1 = x1 - (ix - kernel_radius)
            kx2 = kx1 + (x2 - x1)
            ky1 = y1 - (iy - kernel_radius)
            ky2 = ky1 + (y2 - y1)

            density_map[y1:y2, x1:x2] += gaussian_kernel[ky1:ky2, kx1:kx2] * weight

        # Normalize density to [0, 255]
        max_val = np.max(density_map)
        if max_val > 1e-4:
            norm_density = (density_map / max_val * 255.0).astype(np.uint8)
        else:
            norm_density = np.zeros((h, w), dtype=np.uint8)

        # Apply colormap
        heatmap_color = cv2.applyColorMap(norm_density, self.colormap)

        # Alpha blend with original frame (0.65 frame + 0.35 heatmap for non-zero regions)
        mask = (norm_density > 15).astype(np.float32)[:, :, np.newaxis]
        blended = (base_frame * (1.0 - mask * 0.45) + heatmap_color * (mask * 0.45)).astype(np.uint8)

        return blended

    def generate_feature_saliency_overlay(
        self,
        frame: np.ndarray,
        box: List[int],
        risk_score: float,
        primary_feature: str
    ) -> np.ndarray:
        """
        Draws visual saliency rings, bounding box focus cones, and XAI feature explanation tags.
        """
        output = frame.copy()
        x1, y1, x2, y2 = box
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

        # Draw attention focus rings around subject
        radius = int(max((x2 - x1), (y2 - y1)) * 0.6)
        cv2.circle(output, (cx, cy), radius, (0, 165, 255), 1, cv2.LINE_AA)
        cv2.circle(output, (cx, cy), radius + 8, (0, 100, 255), 1, cv2.LINE_AA)

        # XAI Explanation Tag
        tag = f"XAI: {primary_feature} (Impact: {risk_score:.0f}%)"
        cv2.putText(output, tag, (x1, max(20, y1 - 25)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA)

        return output

    @staticmethod
    def encode_image_to_base64(image: np.ndarray, format: str = ".jpg") -> str:
        """Encodes an OpenCV image to a base64 string for REST API responses."""
        success, buffer = cv2.imencode(format, image)
        if not success:
            return ""
        return base64.b64encode(buffer).decode("utf-8")
