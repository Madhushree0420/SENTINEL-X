import os
import cv2
import numpy as np
import torch
import torch.nn as nn
import torchvision.models as models
from torchvision import transforms
from typing import List, Union, Optional

class ReIDExtractor(nn.Module):
    """
    Hybrid Deep Semantic & Spatial-Color Feature Extractor for Person Re-Identification.
    Fuses deep convolutional feature maps (MobileNetV3) with spatial color histograms
    (Torso & Legs) to produce robust, highly discriminative L2-normalized 512-dim embeddings.
    """
    def __init__(self, embedding_dim: int = 512, device: Optional[str] = None):
        super(ReIDExtractor, self).__init__()
        
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        self.embedding_dim = embedding_dim
        
        # Load lightweight pretrained CNN backbone
        try:
            weights = models.MobileNet_V3_Small_Weights.DEFAULT
            base_model = models.mobilenet_v3_small(weights=weights)
        except Exception:
            base_model = models.mobilenet_v3_small(pretrained=True)
            
        self.features = base_model.features
        self.avgpool = nn.AdaptiveAvgPool2d((1, 1))
        
        self.to(self.device)
        self.eval()

        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((256, 128)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])

    def _extract_spatial_color(self, crop_bgr: np.ndarray) -> np.ndarray:
        """
        Extracts spatial color distributions for upper body (torso) and lower body (legs).
        """
        h, w = crop_bgr.shape[:2]
        
        # Upper torso (20% to 65% height, 10% to 90% width)
        y1_u, y2_u = int(h * 0.20), int(h * 0.65)
        x1_u, x2_u = int(w * 0.10), int(w * 0.90)
        torso = crop_bgr[y1_u:y2_u, x1_u:x2_u]
        
        # Lower legs (65% to 95% height, 10% to 90% width)
        y1_l, y2_l = int(h * 0.65), int(h * 0.95)
        legs = crop_bgr[y1_l:y2_l, x1_u:x2_u]

        # 3D Color Histograms (6x6x6 = 216 bins each)
        if torso.size > 0:
            hist_t = cv2.calcHist([torso], [0, 1, 2], None, [6, 6, 6], [0, 256, 0, 256, 0, 256]).flatten()
            norm_t = np.linalg.norm(hist_t)
            if norm_t > 1e-6:
                hist_t /= norm_t
        else:
            hist_t = np.zeros(216, dtype=np.float32)

        if legs.size > 0:
            hist_l = cv2.calcHist([legs], [0, 1, 2], None, [6, 6, 6], [0, 256, 0, 256, 0, 256]).flatten()
            norm_l = np.linalg.norm(hist_l)
            if norm_l > 1e-6:
                hist_l /= norm_l
        else:
            hist_l = np.zeros(216, dtype=np.float32)

        # 432-dim spatial color descriptor
        return np.concatenate([hist_t, hist_l]).astype(np.float32)

    @torch.no_grad()
    def extract_crop(self, crop_bgr: np.ndarray) -> np.ndarray:
        """
        Extracts a fused L2-normalized 512-dimensional feature embedding from a person crop.
        """
        if crop_bgr is None or crop_bgr.size == 0 or crop_bgr.shape[0] < 10 or crop_bgr.shape[1] < 10:
            vec = np.zeros(self.embedding_dim, dtype=np.float32)
            vec[0] = 1.0
            return vec

        # 1. Deep CNN feature representation (576-dim -> 80-dim compressed)
        crop_rgb = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)
        tensor = self.transform(crop_rgb).unsqueeze(0).to(self.device)
        feat = self.features(tensor)
        feat = self.avgpool(feat)
        cnn_vec = torch.flatten(feat, 1).squeeze(0).cpu().numpy()
        cnn_norm = np.linalg.norm(cnn_vec)
        if cnn_norm > 1e-6:
            cnn_vec /= cnn_norm

        # 2. Spatial Color Descriptor (432-dim)
        color_vec = self._extract_spatial_color(crop_bgr)
        color_norm = np.linalg.norm(color_vec)
        if color_norm > 1e-6:
            color_vec /= color_norm

        # 3. Concatenate (80-dim CNN features + 432-dim Spatial Color = 512-dim)
        fused = np.concatenate([cnn_vec[:80] * 0.3, color_vec * 0.7])
        
        # Ensure exact 512-dim length
        if len(fused) < self.embedding_dim:
            fused = np.pad(fused, (0, self.embedding_dim - len(fused)))
        else:
            fused = fused[:self.embedding_dim]

        # Final L2 Normalization for Cosine Similarity
        final_norm = np.linalg.norm(fused)
        if final_norm > 1e-6:
            fused /= final_norm

        return fused.astype(np.float32)

    @torch.no_grad()
    def extract_batch(self, crops_bgr: List[np.ndarray]) -> np.ndarray:
        """Extracts embeddings for a batch of person crops."""
        embeddings = np.zeros((len(crops_bgr), self.embedding_dim), dtype=np.float32)
        for idx, crop in enumerate(crops_bgr):
            embeddings[idx] = self.extract_crop(crop)
        return embeddings
